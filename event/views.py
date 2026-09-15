from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.db import transaction
from django.core.cache import cache
from datetime import date
from django.core.exceptions import PermissionDenied

from .models import Category, Event, Member, Contact, Message, Venue, Sponsor, Resource, ResourceAllocation, Vendor, Contract, Ticket, Budget, Expense, Attendance, Announcement, RoleChangeLog, UserProfile, Team, TeamMembership, Certificate
from .forms import CategoryForm, EventForm, MemberForm, ContactForm, UserSignupForm, SelfRegistrationForm, VenueForm, SponsorForm, ResourceForm, ResourceAllocationForm, VendorForm, ContractForm, BudgetForm, ExpenseForm, AnnouncementForm, TeamForm, TeamJoinForm, LeaderboardManageForm, CertificateBulkGenerateForm
from .decorators import role_required, organizer_required, admin_required, superuser_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse, FileResponse
from django.utils import timezone
from .utils import generate_ticket_qr, generate_ticket_pdf, generate_pdf_report, generate_certificate_qr, generate_certificate_pdf, user_can_manage_event
import csv
import json
import logging
import os

logger = logging.getLogger('event')

# ==========================================================================
# REPORTING & EXPORT MODULE HELPERS
# ==========================================================================

def check_export_permission(request):
    """
    Checks if the current user has permissions to run exports (staff or admin/organizer profile).
    Raises PermissionDenied if not authorized.
    """
    if request.user.is_superuser or request.user.is_staff:
        return True
    profile = getattr(request.user, 'profile', None)
    if profile and profile.role in ['admin', 'organizer']:
        return True
    raise PermissionDenied("Access Denied: Only administrators and organizers can export data.")

def write_csv_with_bom(response, headers, rows):
    """
    Writes a CSV spreadsheet including the UTF-8 BOM character for Excel compatibility.
    """
    response.write('\ufeff'.encode('utf-8'))
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)

# ==========================================================================
# PUBLIC PAGES
# ==========================================================================


def landing_page(request):
    return render(request, 'home/index.html')

@login_required
def contact_view(request):
    user = request.user
    # Build pre-fill data from the authenticated user's profile
    prefill = {
        'name': f"{user.first_name} {user.last_name}".strip() or user.username,
        'email': user.email,
    }

    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact = form.save(commit=False)
            contact.user = user        # link to authenticated account
            contact.save()
            messages.success(request, "Contact Message Sent Successfully")
            return redirect('contact')
    else:
        form = ContactForm(initial=prefill)
    return render(request, 'contact/contact.html', {'form': form})

# ==========================================================================
# AUTHENTICATION
# ==========================================================================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    # --- Rate-limit constants ---
    MAX_ATTEMPTS = 5
    LOCKOUT_SECONDS = 15 * 60  # 15 minutes

    # Derive a stable cache key from the client IP
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    client_ip = x_forwarded.split(',')[0].strip() if x_forwarded else request.META.get('REMOTE_ADDR', 'unknown')
    rate_key = f'login_attempts_{client_ip}'

    # Check lockout before processing the form at all
    attempt_count = cache.get(rate_key, 0)
    if attempt_count >= MAX_ATTEMPTS:
        messages.error(
            request,
            f"Too many failed login attempts. Please wait 15 minutes before trying again."
        )
        form = AuthenticationForm()
        form.fields['username'].label = 'Username or Email'
        return render(request, 'authentication/login.html', {'form': form})

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        form.fields['username'].label = 'Username or Email'
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user_model = get_user_model()

        user = authenticate(request=request, username=identifier, password=password)

        if user is None and '@' in identifier:
            try:
                user_obj = user_model.objects.get(email__iexact=identifier)
            except user_model.DoesNotExist:
                user_obj = None
            except user_model.MultipleObjectsReturned:
                logger.warning("Duplicate email detected during login attempt: %s", identifier)
                messages.error(request, "Multiple accounts are registered with this email address. Please log in using your unique username instead.")
                return render(request, 'authentication/login.html', {'form': form})

            if user_obj is not None:
                user = user_obj
                if not user.check_password(password):
                    user = None

        if user is not None:
            # Successful login — clear the attempt counter
            cache.delete(rate_key)
            login(request, user)
            messages.success(request, f"Welcome back, {identifier}!")
            return redirect('dashboard')

        # Failed login — increment counter with a rolling 15-minute TTL
        new_count = attempt_count + 1
        cache.set(rate_key, new_count, LOCKOUT_SECONDS)
        remaining = MAX_ATTEMPTS - new_count
        if remaining > 0:
            messages.error(request, f"Invalid username or password. {remaining} attempt{'s' if remaining != 1 else ''} remaining before temporary lockout.")
        else:
            messages.error(request, "Too many failed login attempts. Please wait 15 minutes before trying again.")
    else:
        form = AuthenticationForm()
        form.fields['username'].label = 'Username or Email'

    return render(request, 'authentication/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('landing')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Registration successful! Welcome to EventOS, {user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Registration failed. Please correct the error(s) below.")
    else:
        form = UserSignupForm()

    return render(request, 'authentication/register.html', {'form': form})

def get_dashboard_ai_insights(is_staff=False):
    """Generate AI insights, cached for 5 minutes to avoid blocking every page load."""
    cache_key = f'dashboard_ai_insights_{"staff" if is_staff else "user"}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # 1. Retrieve platform facts — use a single aggregated query
    from django.db.models import Count as DCount
    status_counts = dict(
        Event.objects.values_list('status').annotate(n=DCount('id'))
    )
    total_events = Event.objects.count()
    total_members = Member.objects.count()
    completed_events = status_counts.get('Completed', 0)
    active_events = status_counts.get('Active', 0)

    # Check registration loads (prefetch member counts)
    high_demand_events = []
    for e in Event.objects.filter(status='Active').annotate(reg_count=DCount('members')):
        if e.max_participants > 0:
            pct = (e.reg_count / e.max_participants) * 100
            if pct >= 80:
                high_demand_events.append({'name': e.name, 'pct': int(pct)})

    # Check budgets and expenses (only for staff users)
    budget_alerts = []
    if is_staff:
        all_budgets = Budget.objects.filter(is_active=True).prefetch_related('expenses')
        for b in all_budgets:
            expenses_sum = sum(b.expenses.values_list('amount', flat=True))
            if expenses_sum > b.total_amount:
                budget_alerts.append({
                    'event': b.event.name,
                    'budget': float(b.total_amount),
                    'expenses': float(expenses_sum),
                    'over_by': float(expenses_sum - b.total_amount)
                })

    # Instant local computation engine (executes in <2ms, 0 external network lag)
    insights = []

    # Insight 1: Demand Alert or General Registry Info
    if high_demand_events:
        top_demand = max(high_demand_events, key=lambda x: x['pct'])
        insights.append({
            'title': 'High Registration Demand',
            'description': f"Event '{top_demand['name']}' is at {top_demand['pct']}% capacity. Consider opening additional seating.",
            'type': 'warning'
        })
    else:
        insights.append({
            'title': 'Registration Engagement',
            'description': f"A total of {total_members} members are registered across {total_events} events, showing steady platform engagement.",
            'type': 'success'
        })

    # Insight 2: Financial Health Alert (Staff) or General Category Info (Participants)
    if is_staff:
        if budget_alerts:
            top_overshoot = max(budget_alerts, key=lambda x: x['over_by'])
            insights.append({
                'title': 'Budget Overshoot Alert',
                'description': f"Expenses for '{top_overshoot['event']}' exceeded the budget limit by ₹{top_overshoot['over_by']:.2f}.",
                'type': 'danger'
            })
        else:
            insights.append({
                'title': 'Financial Stability',
                'description': "All active event expenses are currently aligned within their planned budget allocations.",
                'type': 'success'
            })
    else:
        cat_count = Category.objects.filter(is_active=True).count()
        insights.append({
            'title': 'Diverse Categories',
            'description': f"We have {cat_count} different categories of events active. Explore various learning and social meets today!",
            'type': 'success'
        })

    # Insight 3: Completion and Scheduling Info
    if completed_events > 0:
        pct_comp = int((completed_events / total_events) * 100) if total_events > 0 else 0
        insights.append({
            'title': 'Operational Health',
            'description': f"Operational rate is solid with {completed_events} events ({pct_comp}%) successfully completed.",
            'type': 'primary'
        })
    else:
        insights.append({
            'title': 'Operational Schedule',
            'description': f"Currently tracking {active_events} active scheduled events on the operational calendar.",
            'type': 'primary'
        })

    cache.set(cache_key, insights, 300)  # cache for 5 minutes
    return insights

@login_required
def dashboard_router(request):
    """
    Lightweight redirect router:
    - Participants/Volunteers -> /dashboard/participant/
    - Organizers/Admins -> /dashboard/admin/
    """
    profile = getattr(request.user, 'profile', None)
    role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')
    if role in ['organizer', 'admin'] or request.user.is_superuser:
        return redirect('admin_dashboard')
    return redirect('participant_dashboard')


@login_required
def participant_dashboard_view(request):
    """
    Participant & Volunteer dashboard showing personal tickets, certificates,
    upcoming registered events, attendance history, and relevant announcements.
    Redirects organizers/admins to their own dashboard.
    """
    profile = getattr(request.user, 'profile', None)
    role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')

    # Guard: Redirect organizer/admin to admin dashboard
    if (role in ['organizer', 'admin'] or request.user.is_superuser) and role != 'volunteer':
        return redirect('admin_dashboard')

    user = request.user
    user_members = Member.objects.filter(
        Q(user=user) | (Q(email__iexact=user.email) if user.email else Q(pk__in=[]))
    )

    tickets = Ticket.objects.filter(member__in=user_members).select_related('event', 'member', 'event__category', 'event__venue').order_by('-created_at')

    # Upcoming registered events
    upcoming_registered_events = Event.objects.filter(
        members__in=user_members,
        status='Active',
        start_date__gte=date.today()
    ).distinct().select_related('category', 'venue').order_by('start_date')

    # Certificates
    certificates = Certificate.objects.filter(
        Q(user=user) | Q(member__in=user_members)
    ).distinct().select_related('event').order_by('-issued_at')

    # Attendance history
    attendance_history = Attendance.objects.filter(
        member__in=user_members
    ).select_related('event', 'verified_by').order_by('-check_in_time')

    # Announcements relevant to participant
    registered_event_ids = Event.objects.filter(members__in=user_members).values_list('id', flat=True)
    announcements = Announcement.objects.filter(
        Q(audience='all') |
        Q(audience='participant') |
        Q(audience=role) |
        Q(event_id__in=registered_event_ids)
    ).filter(is_active=True).distinct().order_by('-created_at')[:6]

    # Metrics
    total_tickets = tickets.count()
    active_tickets_count = tickets.filter(status=Ticket.TicketStatus.ACTIVE).count()
    completed_events_attended = attendance_history.filter(status=Attendance.AttendanceStatus.PRESENT).count()
    total_certificates = certificates.count()

    context = {
        'tickets': tickets,
        'upcoming_events': upcoming_registered_events,
        'certificates': certificates,
        'attendance_history': attendance_history,
        'announcements': announcements,
        'total_tickets': total_tickets,
        'active_tickets_count': active_tickets_count,
        'completed_events_attended': completed_events_attended,
        'total_certificates': total_certificates,
        'role': role,
    }
    return render(request, 'dashboard/participant_dashboard.html', context)


@login_required
def admin_dashboard_view(request):
    """
    Management dashboard for Admins and Organizers.
    - Admins: See global unrestricted metrics and institutional 'Total Members'.
    - Organizers: See metrics and 'My Event Registrants' scoped to their managed events.
    Redirects participants/volunteers to the participant dashboard.
    """
    profile = getattr(request.user, 'profile', None)
    role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')

    # Guard: Redirect participant/volunteer to participant dashboard
    if role in ['participant', 'volunteer'] and not request.user.is_superuser and not request.user.is_staff:
        return redirect('participant_dashboard')

    is_admin = request.user.is_superuser or role == 'admin'

    if is_admin:
        events_qs = Event.objects.all()
        budgets_qs = Budget.objects.all()
        total_members = Member.objects.count()
        members_label = "Total Members"
        members_sub = "Institutional Directory"
    else:
        # Organizer scope
        events_qs = Event.objects.filter(
            Q(created_by=request.user) |
            Q(co_organizers=request.user) |
            Q(organizers=request.user)
        ).distinct()
        budgets_qs = Budget.objects.filter(event__in=events_qs)
        total_members = Member.objects.filter(event__in=events_qs).count()
        members_label = "My Event Registrants"
        members_sub = "Registrations for My Events"

    # Status counts for events
    status_counts = dict(events_qs.values_list('status').annotate(n=Count('id')))
    total_events = events_qs.count()
    completed_events_count = status_counts.get('Completed', 0)
    active_events_count = status_counts.get('Active', 0)
    pending_events_count = status_counts.get('Pending', 0)

    # Categories
    if is_admin:
        total_categories = Category.objects.count()
        categories_data = Category.objects.annotate(event_count=Count('events'))
    else:
        total_categories = Category.objects.filter(events__in=events_qs).distinct().count()
        categories_data = Category.objects.filter(events__in=events_qs).annotate(
            event_count=Count('events', filter=Q(events__in=events_qs))
        ).distinct()

    chart_labels = [c.name for c in categories_data]
    chart_data = [c.event_count for c in categories_data]

    # Event status chart
    event_status_labels = ['Active', 'Completed', 'Pending']
    event_status_data = [
        active_events_count,
        completed_events_count,
        pending_events_count,
    ]

    # Upcoming and latest events
    upcoming_events = events_qs.filter(
        status='Active',
        start_date__gte=date.today()
    ).select_related('category', 'venue').order_by('start_date')[:5]

    latest_events = events_qs.select_related('category', 'venue').order_by('-created_at')[:5]
    latest_categories = Category.objects.all().order_by('-created_at')[:3]

    # Announcements
    if is_admin:
        announcements = Announcement.objects.filter(is_active=True).distinct().order_by('-created_at')[:5]
    else:
        announcements = Announcement.objects.filter(
            Q(created_by=request.user) |
            Q(event__in=events_qs) |
            Q(audience__in=['all', 'organizer'])
        ).filter(is_active=True).distinct().order_by('-created_at')[:5]

    ai_insights = get_dashboard_ai_insights(is_staff=True)

    context = {
        'is_admin_role': is_admin,
        'role': role,
        'total_categories': total_categories,
        'total_events': total_events,
        'total_members': total_members,
        'members_label': members_label,
        'members_sub': members_sub,
        'completed_events_count': completed_events_count,
        'active_events_count': active_events_count,
        'pending_events_count': pending_events_count,
        'latest_categories': latest_categories,
        'latest_events': latest_events,
        'upcoming_events': upcoming_events,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
        'event_status_labels': event_status_labels,
        'event_status_data': event_status_data,
        'global_announcements': announcements,
        'ai_insights': ai_insights,
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def dashboard_view(request):
    # Single query for all event status counts
    status_counts = dict(Event.objects.values_list('status').annotate(n=Count('id')))
    total_events = Event.objects.count()
    total_categories = Category.objects.count()
    total_members = Member.objects.count()
    completed_events_count = status_counts.get('Completed', 0)

    # Query latest objects
    is_staff_or_admin = request.user.is_staff or (getattr(request.user, 'profile', None) and request.user.profile.role in ['admin', 'organizer'])
    latest_categories = Category.objects.all().order_by('-created_at')[:3]
    if is_staff_or_admin:
        latest_events = Event.objects.all().order_by('-created_at')[:3]
    else:
        latest_events = Event.objects.filter(is_active=True).exclude(status=Event.EventStatus.PENDING).order_by('-created_at')[:3]

    # Upcoming active events
    upcoming_events = Event.objects.filter(
        status='Active',
        start_date__gte=date.today()
    ).order_by('start_date')[:3]

    # Category distribution for Chart 1
    categories_data = Category.objects.annotate(event_count=Count('events'))
    chart_labels = [c.name for c in categories_data]
    chart_data = [c.event_count for c in categories_data]

    # Event status counts for Chart 2 — reuse status_counts, no extra queries
    event_status_labels = ['Active', 'Completed', 'Pending']
    event_status_data = [
        status_counts.get('Active', 0),
        completed_events_count,
        status_counts.get('Pending', 0),
    ]

    # Generate live AI or offline insights (cached for 5 minutes)
    ai_insights = get_dashboard_ai_insights(is_staff=request.user.is_staff)

    context = {
        'total_categories': total_categories,
        'total_events': total_events,
        'total_members': total_members,
        'completed_events_count': completed_events_count,
        'latest_categories': latest_categories,
        'latest_events': latest_events,
        'upcoming_events': upcoming_events,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
        'event_status_labels': event_status_labels,
        'event_status_data': event_status_data,
        'ai_insights': ai_insights,
    }
    return render(request, 'dashboard/dashboard.html', context)

@login_required
def profile_view(request):
    user = request.user
    from event.models import UserProfile
    # Single get_or_create — avoids the double DB hit from the old duplicated call
    user_profile, _ = UserProfile.objects.get_or_create(user=user)

    if request.method == 'POST':
        # Handle Profile Update
        if 'edit_profile' in request.POST:
            user.first_name = request.POST.get('first_name', user.first_name).strip()
            user.last_name = request.POST.get('last_name', user.last_name).strip()
            user.email = request.POST.get('email', user.email).strip()
            user.save()
            # Handle profile photo
            if 'profile_photo' in request.FILES:
                user_profile.profile_photo = request.FILES['profile_photo']
            user_profile.phone = request.POST.get('phone', user_profile.phone).strip()
            user_profile.bio = request.POST.get('bio', user_profile.bio).strip()
            
            # Save style preferences
            user_profile.theme_preference = request.POST.get('theme_preference', user_profile.theme_preference)
            user_profile.accent_color = request.POST.get('accent_color', user_profile.accent_color)
            user_profile.font = request.POST.get('font', user_profile.font)
            user_profile.border_radius = request.POST.get('border_radius', user_profile.border_radius)
            user_profile.compact_mode = 'compact_mode' in request.POST
            user_profile.animations_enabled = 'animations_enabled' in request.POST
            user_profile.reduced_motion = 'reduced_motion' in request.POST
            
            # Save settings / localization
            user_profile.timezone = request.POST.get('timezone', user_profile.timezone).strip()
            user_profile.language = request.POST.get('language', user_profile.language).strip()
            user_profile.notifications_enabled = 'notifications_enabled' in request.POST
            
            user_profile.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('profile')

        # Handle Password Change
        elif 'change_password' in request.POST:
            pass_form = PasswordChangeForm(user, request.POST)
            if pass_form.is_valid():
                pass_form.save()
                messages.success(request, "Password changed successfully.")
                return redirect('profile')
            else:
                messages.error(request, "Error changing password. Please make sure data matches.")
                return render(request, 'authentication/profile.html', {
                    'pass_form': pass_form,
                    'user_profile': user_profile,
                })

    pass_form = PasswordChangeForm(user)
    return render(request, 'authentication/profile.html', {
        'pass_form': pass_form,
        'user_profile': user_profile,
    })

# ==========================================================================
# CATEGORY CRUD
# ==========================================================================

@login_required
def category_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view categories.")
    categories = Category.objects.filter(is_active=True).order_by('-created_at')
    
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"categories_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Category Name', 'Description', 'Active Events Count']
        
        rows = []
        for cat in categories:
            active_events = cat.events.filter(is_active=True).count()
            rows.append([
                cat.name,
                cat.description or 'No Description',
                active_events
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Event Categories Report",
                headers=headers,
                data=rows,
                col_widths=[150, 300, 90],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(categories)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'category/category-list.html', {'categories': categories})

@login_required
def create_category(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can create categories.")
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Category Created Successfully")
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'category/create-category.html', {'form': form})

@login_required
def category_details(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view category details.")
    category = get_object_or_404(Category, pk=pk)
    associated_events = category.events.all()
    return render(request, 'category/category-details.html', {
        'category': category,
        'associated_events': associated_events
    })

@login_required
def edit_category(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit categories.")
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category Updated Successfully")
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'category/edit-category.html', {'form': form, 'category': category})

@login_required
def delete_category(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete categories.")
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.is_active = False
        category.save()
        messages.success(request, "Category Archived Successfully")
        return redirect('category_list')
    return render(request, 'category/delete-category.html', {'category': category})


# ==========================================================================
# ANNOUNCEMENT CRUD
# ==========================================================================

@login_required
def announcement_list(request):
    role = getattr(request.user, 'profile', None).role if hasattr(request.user, 'profile') else 'viewer'
    is_manager = request.user.is_staff or role in ['admin', 'organizer']

    if is_manager:
        announcements = Announcement.objects.all().order_by('-created_at')
    else:
        user_registered_event_ids = Member.objects.filter(user=request.user, is_active=True).values_list('event_id', flat=True)
        user_organized_event_ids = request.user.organized_events.filter(is_active=True).values_list('id', flat=True)
        user_event_ids = list(set(list(user_registered_event_ids) + list(user_organized_event_ids)))

        announcements = Announcement.objects.filter(is_active=True).filter(
            Q(event__isnull=True) | Q(event_id__in=user_event_ids)
        ).filter(
            Q(audience='all') |
            Q(audience=role) |
            (Q(audience='organizer') if role in ['admin', 'organizer'] else Q(pk__in=[])) |
            (Q(audience='volunteer') if role == 'volunteer' else Q(pk__in=[])) |
            (Q(audience='participant') if role == 'viewer' else Q(pk__in=[]))
        ).order_by('-created_at')

    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        filename_base = f"announcements_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Title', 'Content', 'Event', 'Audience', 'Created At']
        rows = []
        for ann in announcements:
            rows.append([
                ann.title,
                ann.content,
                ann.event.name if ann.event else 'Global',
                ann.get_audience_display(),
                ann.created_at.strftime('%Y-%m-%d %H:%M')
            ])
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="System Announcements Report",
                headers=headers,
                data=rows,
                col_widths=[100, 200, 80, 80, 80],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(announcements)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response

    return render(request, 'announcement/announcement_list.html', {
        'announcements': announcements,
        'is_manager': is_manager
    })


@login_required
def announcement_details(request, pk):
    role = getattr(request.user, 'profile', None).role if hasattr(request.user, 'profile') else 'viewer'
    is_manager = request.user.is_staff or role in ['admin', 'organizer']
    
    announcement = get_object_or_404(Announcement, pk=pk)
    
    if not is_manager:
        if not announcement.is_active:
            raise PermissionDenied("This announcement is archived.")
        if announcement.event:
            is_member = Member.objects.filter(user=request.user, event=announcement.event, is_active=True).exists()
            is_org = announcement.event.organizers.filter(pk=request.user.pk).exists()
            if not (is_member or is_org):
                raise PermissionDenied("You do not have permission to view this announcement.")
        if announcement.audience != 'all' and announcement.audience != role:
            if not (announcement.audience == 'organizer' and role in ['admin', 'organizer']):
                raise PermissionDenied("This announcement is not targeted to your role.")

    return render(request, 'announcement/announcement_details.html', {
        'announcement': announcement,
        'is_manager': is_manager
    })


@login_required
def create_announcement(request):
    role = getattr(request.user, 'profile', None).role if hasattr(request.user, 'profile') else 'viewer'
    is_manager = request.user.is_staff or role in ['admin', 'organizer']
    if not is_manager:
        raise PermissionDenied("Only staff members and event coordinators can post announcements.")

    if request.method == 'POST':
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.created_by = request.user
            announcement.save()
            messages.success(request, "Announcement published successfully.")
            return redirect('announcement_list')
    else:
        form = AnnouncementForm()
    return render(request, 'announcement/create_announcement.html', {'form': form})


@login_required
def edit_announcement(request, pk):
    role = getattr(request.user, 'profile', None).role if hasattr(request.user, 'profile') else 'viewer'
    is_manager = request.user.is_staff or role in ['admin', 'organizer']
    if not is_manager:
        raise PermissionDenied("Only managers can edit announcements.")

    announcement = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, instance=announcement)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.updated_by = request.user
            announcement.save()
            messages.success(request, "Announcement updated successfully.")
            return redirect('announcement_list')
    else:
        form = AnnouncementForm(instance=announcement)
    return render(request, 'announcement/edit_announcement.html', {
        'form': form,
        'announcement': announcement
    })


@login_required
def delete_announcement(request, pk):
    role = getattr(request.user, 'profile', None).role if hasattr(request.user, 'profile') else 'viewer'
    is_manager = request.user.is_staff or role in ['admin', 'organizer']
    if not is_manager:
        raise PermissionDenied("Only managers can delete announcements.")

    announcement = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        announcement.is_active = False
        announcement.save()
        messages.success(request, "Announcement archived successfully.")
        return redirect('announcement_list')
    return render(request, 'announcement/delete_announcement.html', {'announcement': announcement})


@login_required
def unarchive_announcement(request, pk):
    role = getattr(request.user, 'profile', None).role if hasattr(request.user, 'profile') else 'viewer'
    is_manager = request.user.is_staff or role in ['admin', 'organizer']
    if not is_manager:
        raise PermissionDenied("Only managers can restore announcements.")

    announcement = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        announcement.is_active = True
        announcement.save()
        messages.success(request, "Announcement restored successfully.")
        return redirect('announcement_details', pk=announcement.id)
    return redirect('announcement_list')



# ==========================================================================
# EVENT CRUD
# ==========================================================================

def can_manage_event(user, event):
    return user_can_manage_event(user, event)


@login_required
def event_list(request):
    # Support filter query parameters
    events = Event.objects.filter(is_active=True).select_related('category', 'venue').prefetch_related('organizers', 'members').order_by('-created_at')
    
    # Hide pending events from regular participants (only admins, staff, and organizers/creators can see pending events)
    # Hide private events unless staff, organizer, or registered attendee
    user = request.user
    filtered_events = []
    for event in events:
        if event.status == Event.EventStatus.PENDING and not can_manage_event(user, event):
            continue

        if event.visibility == Event.Visibility.PRIVATE:
            is_authorized = can_manage_event(user, event) or event.members.filter(user=user).exists()
            if not is_authorized:
                continue
        filtered_events.append(event)
        
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"events_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Event Name', 'Category', 'Venue', 'Start Date', 'End Date', 'Status', 'Capacity', 'Registered']
        
        rows = []
        for event in filtered_events:
            # Python-side filtering to leverage prefetched members without DB queries
            active_count = sum(1 for m in event.members.all() if m.status == 'Active')
            rows.append([
                event.name,
                event.category.name,
                event.venue.name if event.venue else "TBD",
                event.start_date.strftime('%Y-%m-%d'),
                event.end_date.strftime('%Y-%m-%d'),
                event.status,
                event.max_participants,
                active_count
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Events Schedule Report",
                headers=headers,
                data=rows,
                col_widths=[160, 80, 80, 80, 80, 60, 60, 60],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(filtered_events)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
        
    has_pending = any(e.status == Event.EventStatus.PENDING for e in filtered_events)
    return render(request, 'event/event-list.html', {
        'events': filtered_events,
        'has_pending': has_pending
    })

@login_required
def create_event(request):
    # Allow staff, admins, or organizers to create
    user_role = getattr(request.user, 'profile', None).role if getattr(request.user, 'profile', None) else 'viewer'
    if not request.user.is_staff and user_role not in ['admin', 'organizer']:
        raise PermissionDenied("You do not have permission to create events.")
        
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            if request.user.is_authenticated:
                event.created_by = request.user
            event.save()
            form.save_m2m()
            messages.success(request, "Event Created Successfully")
            return redirect('event_list')
    else:
        form = EventForm()
    return render(request, 'event/create-event.html', {'form': form})

@login_required
def event_details(request, pk):
    event = get_object_or_404(Event, pk=pk)
    user = request.user
    
    # Pending events authorization check: participants cannot view pending events awaiting approval
    if event.status == Event.EventStatus.PENDING and not can_manage_event(user, event):
        raise PermissionDenied("This event is pending approval by administrators and cannot be viewed.")

    # Visibility authorization check
    if event.visibility == Event.Visibility.PRIVATE:
        is_authorized = (
            user.is_staff or 
            getattr(user, 'is_superuser', False) or 
            (getattr(user, 'profile', None) and user.profile.role in ['admin', 'organizer']) or 
            can_manage_event(user, event) or 
            event.members.filter(user=user).exists()
        )
        if not is_authorized:
            raise PermissionDenied("This event is private and you are not authorized to view it.")
            
    # Check if the user is registered
    is_registered = Member.objects.filter(event=event, user=user).exists()
    if not is_registered and user.email:
        is_registered = Member.objects.filter(event=event, email__iexact=user.email).exists()
        
    # Capacity utilization stats
    registered_members = event.members.all()
    registered_count = registered_members.count()
    capacity_utilization = 0
    if event.max_participants > 0:
        capacity_utilization = int((registered_count / event.max_participants) * 100)
    remaining_seats = max(0, event.max_participants - registered_count)
    
    # Duration calculate
    duration_days = (event.end_date - event.start_date).days
    
    # Timeline generation
    timeline_nodes = [
        {'title': 'Created', 'completed': True, 'desc': 'Event logged in repository'},
    ]
    today = date.today()
    if today >= event.registration_deadline:
        timeline_nodes.append({'title': 'Registration Closed', 'completed': True, 'desc': 'No longer accepting new submissions'})
    else:
        timeline_nodes.append({'title': 'Registration Open', 'completed': True, 'desc': f"Deadline: {event.registration_deadline.strftime('%d %b, %Y')}"})
        
    if event.status == Event.EventStatus.ACTIVE:
        timeline_nodes.append({'title': 'Running', 'completed': True, 'desc': 'Event is currently active'})
    elif event.status == Event.EventStatus.COMPLETED:
        timeline_nodes.append({'title': 'Running', 'completed': True, 'desc': 'Event commenced'})
        timeline_nodes.append({'title': 'Completed', 'completed': True, 'desc': 'Event successfully completed'})
    elif event.status == Event.EventStatus.CANCELLED:
        timeline_nodes.append({'title': 'Cancelled', 'completed': True, 'desc': 'Event cancelled'})
    else:
        timeline_nodes.append({'title': 'Pending Schedule', 'completed': False, 'desc': 'Awaiting operational activation'})

    # Similar Events Scoring
    similar_events_scored = []
    other_events = Event.objects.filter(is_active=True, visibility=Event.Visibility.PUBLIC).exclude(pk=event.pk)
    event_org_ids = set(event.organizers.values_list('id', flat=True))
    
    for other in other_events:
        score = 0
        if other.category == event.category:
            score += 3
        if other.venue == event.venue:
            score += 2
        other_org_ids = set(other.organizers.values_list('id', flat=True))
        if event_org_ids & other_org_ids:
            score += 1
        if score > 0:
            similar_events_scored.append((other, score))
            
    similar_events_scored.sort(key=lambda x: x[1], reverse=True)
    similar_events = [item[0] for item in similar_events_scored[:3]]

    # Media and files queries
    gallery_images = event.gallery_images.all()
    attachments = event.attachments.all()
    
    # Permission context flag
    user_can_edit = can_manage_event(user, event)

    user_team = None
    if user.is_authenticated and event.is_team_event:
        membership = TeamMembership.objects.filter(team__event=event, user=user).select_related('team').first()
        if membership:
            user_team = membership.team

    return render(request, 'event/event-details.html', {
        'event': event,
        'registered_members': registered_members,
        'registered_count': registered_count,
        'is_registered': is_registered,
        'capacity_utilization': capacity_utilization,
        'remaining_seats': remaining_seats,
        'duration_days': duration_days,
        'timeline_nodes': timeline_nodes,
        'similar_events': similar_events,
        'gallery_images': gallery_images,
        'attachments': attachments,
        'user_can_edit': user_can_edit,
        'user_team': user_team,
    })

@login_required
def edit_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, event):
        raise PermissionDenied("You do not have permission to edit this event.")
        
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            evt = form.save(commit=False)
            evt.updated_by = request.user
            evt.save()
            form.save_m2m()
            messages.success(request, "Event Updated Successfully")
            return redirect('event_list')
    else:
        form = EventForm(instance=event)
    return render(request, 'event/edit-event.html', {'form': form, 'event': event})

@login_required
def delete_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, event):
        raise PermissionDenied("You do not have permission to delete this event.")
        
    if request.method == 'POST':
        event.delete()
        messages.success(request, "Event Deleted Successfully")
        return redirect('event_list')
    return render(request, 'event/delete-event.html', {'event': event})

@login_required
def duplicate_event(request, pk):
    original_event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, original_event):
        raise PermissionDenied("You do not have permission to duplicate this event.")
        
    duplicated = Event.objects.create(
        name=f"Copy of {original_event.name}",
        category=original_event.category,
        venue=original_event.venue,
        start_date=original_event.start_date,
        end_date=original_event.end_date,
        start_time=original_event.start_time,
        end_time=original_event.end_time,
        max_participants=original_event.max_participants,
        registration_deadline=original_event.registration_deadline,
        banner=original_event.banner,
        description=original_event.description,
        full_description=original_event.full_description,
        operational_requirements=original_event.operational_requirements,
        status=Event.EventStatus.PENDING,
        visibility=original_event.visibility,
        waiting_list_enabled=original_event.waiting_list_enabled,
        created_by=request.user
    )
    duplicated.sponsors.set(original_event.sponsors.all())
    duplicated.organizers.set(original_event.organizers.all())
    
    messages.success(request, "Event duplicated successfully! Edit details below.")
    return redirect('edit_event', pk=duplicated.pk)

@login_required
def approve_event(request, pk):
    profile = getattr(request.user, 'profile', None)
    is_admin = request.user.is_staff or (profile and profile.role in ['admin', 'organizer'])
    if not is_admin:
        raise PermissionDenied("Only administrators and staff can approve events.")
    event = get_object_or_404(Event, pk=pk)
    event.status = Event.EventStatus.ACTIVE
    event.save()
    messages.success(request, f"Event '{event.name}' has been Approved and Activated successfully.")
    next_url = request.GET.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('event_details', pk=event.id)

@login_required
def event_calendar(request):
    categories = Category.objects.filter(is_active=True)
    venues = Venue.objects.filter(is_active=True)
    return render(request, 'event/event-calendar.html', {
        'categories': categories,
        'venues': venues
    })

@login_required
def events_calendar_api(request):
    start_str = request.GET.get('start')
    end_str = request.GET.get('end')
    category_id = request.GET.get('category_id')
    venue_id = request.GET.get('venue_id')
    status = request.GET.get('status')
    q = request.GET.get('q')

    events = Event.objects.filter(is_active=True)

    if start_str:
        events = events.filter(end_date__gte=start_str.split('T')[0])
    if end_str:
        events = events.filter(start_date__lte=end_str.split('T')[0])

    if category_id:
        events = events.filter(category_id=category_id)
    if venue_id:
        events = events.filter(venue_id=venue_id)
    if status:
        events = events.filter(status=status)
    if q:
        events = events.filter(Q(name__icontains=q) | Q(description__icontains=q))

    user = request.user
    serialized_events = []

    for event in events:
        if event.status == Event.EventStatus.PENDING and not can_manage_event(user, event):
            continue

        if event.visibility == Event.Visibility.PRIVATE:
            is_authorized = can_manage_event(user, event) or event.members.filter(user=user).exists()
            if not is_authorized:
                continue

        color = '#2563EB'
        if event.category.code == 'CAT-TECH':
            color = '#4F46E5'
        elif event.category.code == 'CAT-CULT':
            color = '#EC4899'
        elif event.category.code == 'CAT-SPRT':
            color = '#10B981'

        if event.status == Event.EventStatus.CANCELLED:
            color = '#EF4444'
        elif event.status == Event.EventStatus.COMPLETED:
            color = '#6B7280'

        from django.urls import reverse
        event_url = reverse('event_details', args=[event.pk])

        serialized_events.append({
            'id': event.id,
            'title': event.name,
            'start': f"{event.start_date}T{event.start_time}",
            'end': f"{event.end_date}T{event.end_time}",
            'url': event_url,
            'color': color,
            'description': event.description,
            'venue_name': event.venue.name if event.venue else "TBD",
            'category_name': event.category.name,
            'status': event.status
        })

    return JsonResponse(serialized_events, safe=False)

def promote_waiting_list(event):
    import uuid
    with transaction.atomic():
        current_active = Member.objects.filter(event=event, status='Active').count()
        if current_active < event.max_participants:
            # Find the oldest pending member
            next_member = Member.objects.filter(event=event, status='Pending').order_by('registration_date').first()
            if next_member:
                next_member.status = 'Active'
                if not next_member.registration_number:
                    next_member.registration_number = f"REG-{event.id}-{next_member.id}"
                next_member.save(update_fields=['status', 'registration_number'])
                
                # Generate Ticket for the newly promoted member
                ticket, created = Ticket.objects.get_or_create(
                    member=next_member,
                    event=event,
                    defaults={
                        'ticket_number': f"TKT-{next_member.id}-{str(uuid.uuid4())[:8].upper()}",
                        'status': Ticket.TicketStatus.ACTIVE
                    }
                )
                if created or not ticket.qr_code or not ticket.pdf_file:
                    generate_ticket_qr(ticket)
                    generate_ticket_pdf(ticket)
                    ticket.save()
            else:
                next_member = None
        else:
            next_member = None

    if next_member:
        # Send email notifications/delayed task
        from .tasks import send_registration_email
        try:
            send_registration_email.delay(next_member.id)
        except Exception:
            pass
        
        # Recurse in case there are more spots
        promote_waiting_list(event)

@login_required
def event_self_register(request, pk):
    import uuid
    event = get_object_or_404(Event, pk=pk)
    
    if event.registration_deadline < date.today():
        messages.error(request, "Registration deadline has passed for this event.")
        return redirect('event_details', pk=pk)
        
    if event.status == Event.EventStatus.PENDING and not can_manage_event(request.user, event):
        messages.error(request, "This event is currently pending approval by administrators and is not accepting registrations.")
        return redirect('event_list')

    if event.status in ['Completed', 'Cancelled']:
        messages.error(request, f"This event is {event.status.lower()} and no longer accepting registrations.")
        return redirect('event_details', pk=pk)

    is_registered = Member.objects.filter(event=event, user=request.user).exists()
    if not is_registered and request.user.email:
        is_registered = Member.objects.filter(event=event, email__iexact=request.user.email).exists()

    if is_registered:
        messages.warning(request, "You are already registered for this event.")
        return redirect('event_details', pk=pk)

    current_participants = Member.objects.filter(event=event, status='Active').count()
    is_waitlist = False
    if current_participants >= event.max_participants:
        if event.waiting_list_enabled:
            is_waitlist = True
        else:
            messages.error(request, "Sorry, this event has reached its maximum capacity.")
            return redirect('event_details', pk=pk)

    if request.method == 'POST':
        form = SelfRegistrationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                member = form.save(commit=False)
                member.event = event
                member.user = request.user
                member.name = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
                member.email = request.user.email
                if is_waitlist:
                    member.status = 'Pending'
                else:
                    member.status = 'Active'
                member.save()
                
                if member.status == 'Active':
                    # Generate registration number
                    member.registration_number = f"REG-{event.id}-{member.id}"
                    member.save(update_fields=['registration_number'])
                    
                    # Generate Ticket
                    ticket = Ticket.objects.create(
                        member=member,
                        event=event,
                        ticket_number=f"TKT-{member.id}-{str(uuid.uuid4())[:8].upper()}",
                        status=Ticket.TicketStatus.ACTIVE
                    )
                    generate_ticket_qr(ticket)
                    generate_ticket_pdf(ticket)
                    ticket.save()
            
            if member.status == 'Active':
                # Send registration email task
                from .tasks import send_registration_email
                try:
                    send_registration_email.delay(member.id)
                except Exception:
                    pass
                
                messages.success(request, f"Successfully registered for {event.name}! Your ticket has been generated.")
                return redirect('registration_success', ticket_uuid=ticket.uuid)
            else:
                messages.info(request, f"Successfully joined the waiting list for {event.name}. We will notify you if a spot opens up!")
                return redirect('event_details', pk=pk)
    else:
        form = SelfRegistrationForm()

    return render(request, 'event/self-register.html', {
        'form': form,
        'event': event
    })

# ==========================================================================
# MEMBER CRUD
# ==========================================================================

@login_required
def member_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view the registration list.")
    members = Member.objects.all().select_related('event').order_by('-created_at')
    
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"members_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Attendee Name', 'Email', 'Department', 'Role', 'Registered Event', 'Registration Date', 'Status']
        
        rows = []
        for m in members:
            rows.append([
                m.name,
                m.email,
                m.department,
                m.role,
                m.event.name,
                m.registration_date.strftime('%Y-%m-%d %H:%M') if m.registration_date else 'N/A',
                m.status
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Registered Members Directory",
                headers=headers,
                data=rows,
                col_widths=[100, 120, 80, 80, 130, 80, 50],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(members)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'member/member-list.html', {'members': members})

@login_required
def joined_events(request):
    if request.user.is_staff:
        members = Member.objects.all().select_related('event', 'event__venue', 'event__category').order_by('-created_at')
    else:
        members = Member.objects.filter(
            Q(user=request.user) | Q(email__iexact=request.user.email if request.user.email else '___nonexistent___')
        ).select_related('event', 'event__venue', 'event__category').order_by('-created_at')
    
    active_passes_count = members.filter(status='Active').count() if hasattr(members, 'filter') else sum(1 for m in members if getattr(m, 'status', None) == 'Active')
    return render(request, 'member/joined-events.html', {
        'members': members,
        'active_passes_count': active_passes_count
    })

@login_required
def add_member(request):
    import uuid
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can manually add registrations.")
    if request.method == 'POST':
        form = MemberForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                member = form.save(commit=False)
                event = member.event
                current_participants = Member.objects.filter(event=event, status='Active').count()
                if current_participants >= event.max_participants:
                    if event.waiting_list_enabled:
                        member.status = 'Pending'
                    else:
                        messages.error(request, "Event is at full capacity and waiting list is disabled.")
                        return render(request, 'member/add-member.html', {'form': form})
                else:
                    member.status = 'Active'
                
                member.save()
                
                # If active, generate ticket
                if member.status == 'Active':
                    if not member.registration_number:
                        member.registration_number = f"REG-{event.id}-{member.id}"
                        member.save(update_fields=['registration_number'])
                    ticket = Ticket.objects.create(
                        member=member,
                        event=event,
                        ticket_number=f"TKT-{member.id}-{str(uuid.uuid4())[:8].upper()}",
                        status=Ticket.TicketStatus.ACTIVE
                    )
                    generate_ticket_qr(ticket)
                    generate_ticket_pdf(ticket)
                    ticket.save()
            
            if member.status == 'Active':
                from .tasks import send_registration_email
                try:
                    send_registration_email.delay(member.id)
                except Exception:
                    pass
                messages.success(request, "Member Added Successfully")
            else:
                messages.info(request, "Event capacity reached. Member placed on waiting list.")
            return redirect('member_list')
    else:
        form = MemberForm()
    return render(request, 'member/add-member.html', {'form': form})

@login_required
def member_details(request, pk):
    member = get_object_or_404(Member, pk=pk)
    if not request.user.is_staff and member.user != request.user and member.email.lower() != request.user.email.lower():
        raise PermissionDenied("You do not have permission to view this registration.")
    
    # Retrieve tickets associated with the member
    tickets = member.tickets.all()
    return render(request, 'member/member-details.html', {
        'member': member,
        'tickets': tickets
    })

@login_required
def edit_member(request, pk):
    import uuid
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit registration details.")
    member = get_object_or_404(Member, pk=pk)
    event = member.event
    old_status = member.status
    if request.method == 'POST':
        form = MemberForm(request.POST, instance=member)
        if form.is_valid():
            member = form.save()
            # If status changed from Active to Inactive/Pending, run promotion
            if old_status == 'Active' and member.status != 'Active':
                promote_waiting_list(event)
            # If status changed from Inactive/Pending to Active and doesn't have a ticket, generate one
            elif old_status != 'Active' and member.status == 'Active':
                if not member.registration_number:
                    member.registration_number = f"REG-{event.id}-{member.id}"
                    member.save(update_fields=['registration_number'])
                ticket, created = Ticket.objects.get_or_create(
                    member=member,
                    event=event,
                    defaults={
                        'ticket_number': f"TKT-{member.id}-{str(uuid.uuid4())[:8].upper()}",
                        'status': Ticket.TicketStatus.ACTIVE
                    }
                )
                if created or not ticket.qr_code or not ticket.pdf_file:
                    generate_ticket_qr(ticket)
                    generate_ticket_pdf(ticket)
                    ticket.save()
            messages.success(request, "Member Updated Successfully")
            return redirect('member_list')
    else:
        form = MemberForm(instance=member)
    return render(request, 'member/edit-member.html', {'form': form, 'member': member})

@login_required
def delete_member(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete registration details.")
    member = get_object_or_404(Member, pk=pk)
    event = member.event
    if request.method == 'POST':
        member.delete()
        promote_waiting_list(event)
        messages.success(request, "Member Deleted Successfully")
        return redirect('member_list')
    return render(request, 'category/delete-category.html', {
        'delete_member_flag': True,
        'member': member
    })

# ==========================================================================
# REPORTS
# ==========================================================================

@login_required
def completed_events(request):
    events = Event.objects.filter(status='Completed').order_by('-start_date')
    return render(request, 'member/completed-events.html', {'events': events})

# ==========================================================================
# MESSAGING SYSTEM VIEWS
# ==========================================================================

def check_event_chat_permission(user, event):
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    role = profile.role if profile else ('organizer' if user.is_staff else 'participant')
    if role == 'admin':
        return True
    if role == 'organizer' or user.is_staff:
        # Organizers can access chat if they created or co-organize the event
        if event.created_by == user or user in event.co_organizers.all() or user in event.organizers.all():
            return True
    return Member.objects.filter(
        Q(user=user) | Q(email__iexact=user.email if user.email else '___nonexistent___'),
        event=event,
        status='Active'
    ).exists()

def can_user_dm_recipient(sender, recipient):
    """
    Validates whether the sender has permission to initiate or view a DM with recipient.
    - Admins/Superusers: Can message any registered user.
    - Active Threads: Any user can continue an existing conversation initiated by either party.
    - Organizers: Can message attendees of their managed events and fellow staff/organizers/admins.
    - Participants/Volunteers: Can only message organizers/coordinators of their enrolled events,
      or teammates from their joined teams.
    """
    if sender.id == recipient.id:
        return False

    profile = getattr(sender, 'profile', None)
    role = profile.role if profile else ('organizer' if sender.is_staff else 'participant')
    if sender.is_superuser or role == 'admin':
        return True

    # Check if an active direct message thread exists between the two users
    if Message.objects.filter(
        Q(sender=sender, recipient=recipient) | Q(sender=recipient, recipient=sender)
    ).exists():
        return True

    if role == 'organizer' or (sender.is_staff and role not in ['participant', 'volunteer']):
        recipient_profile = getattr(recipient, 'profile', None)
        recip_role = recipient_profile.role if recipient_profile else ('organizer' if recipient.is_staff else 'participant')
        if recipient.is_superuser or recipient.is_staff or recip_role in ['admin', 'organizer']:
            return True

        managed_events = Event.objects.filter(
            Q(created_by=sender) | Q(co_organizers=sender) | Q(organizers=sender)
        ).distinct()
        recipient_emails = [recipient.email.lower()] if recipient.email else []
        return Member.objects.filter(
            Q(user=recipient) | Q(email__in=recipient_emails),
            event__in=managed_events,
            status='Active'
        ).exists()

    # Participant or Volunteer
    user_emails = [sender.email.lower()] if sender.email else []
    enrolled_events = Event.objects.filter(
        Q(members__user=sender) | Q(members__email__in=user_emails),
        members__status='Active'
    ).distinct()

    # Is recipient an event creator or organizer/co-organizer for an event the user is in?
    is_coordinator = enrolled_events.filter(
        Q(created_by=recipient) | Q(co_organizers=recipient) | Q(organizers=recipient)
    ).exists()
    if is_coordinator:
        return True

    # Is recipient in the same joined team?
    user_teams = TeamMembership.objects.filter(user=sender, status='Joined').values_list('team_id', flat=True)
    is_teammate = TeamMembership.objects.filter(
        team_id__in=user_teams,
        user=recipient,
        status='Joined'
    ).exists()
    return is_teammate

def get_chat_sidebar_data(user):
    User = get_user_model()
    profile = getattr(user, 'profile', None)
    role = profile.role if profile else ('organizer' if user.is_staff else 'participant')
    is_admin = user.is_superuser or role == 'admin'
    is_organizer = (role == 'organizer') or (user.is_staff and not is_admin)

    # 1. Retrieve active DM threads (users with whom messages exist)
    sent_recipients = Message.objects.filter(sender=user, recipient__isnull=False).values_list('recipient', flat=True)
    received_senders = Message.objects.filter(recipient=user).values_list('sender', flat=True)
    active_user_ids = set(list(sent_recipients) + list(received_senders))
    active_chats = User.objects.filter(pk__in=active_user_ids).order_by('username')

    # 2. Scoped Contacts & Events based on Role
    if is_admin:
        all_users = User.objects.exclude(pk=user.pk).order_by('username')
        all_events = Event.objects.all().order_by('name')
        contact_list_title = "All System Users"
        contact_metric_label = "System Users"
    elif is_organizer:
        managed_events = Event.objects.filter(
            Q(created_by=user) | Q(co_organizers=user) | Q(organizers=user)
        ).distinct()
        all_events = managed_events.order_by('name')

        attendee_members = Member.objects.filter(event__in=managed_events, status='Active')
        attendee_user_ids = attendee_members.exclude(user__isnull=True).values_list('user_id', flat=True)
        attendee_emails = attendee_members.exclude(email='').values_list('email', flat=True)
        attendee_users_by_email = User.objects.filter(email__in=attendee_emails).values_list('id', flat=True)
        staff_users = User.objects.filter(
            Q(is_superuser=True) | Q(is_staff=True) | Q(profile__role__in=['admin', 'organizer'])
        ).values_list('id', flat=True)

        allowed_user_ids = set(attendee_user_ids) | set(attendee_users_by_email) | set(staff_users) | active_user_ids
        allowed_user_ids.discard(user.id)
        all_users = User.objects.filter(pk__in=allowed_user_ids).order_by('username')
        contact_list_title = "My Event Attendees & Staff"
        contact_metric_label = "Reachable Users"
    else:
        # Participant / Volunteer
        user_emails = [user.email.lower()] if user.email else []
        enrolled_events = Event.objects.filter(
            Q(members__user=user) | Q(members__email__in=user_emails),
            members__status='Active'
        ).distinct()
        all_events = enrolled_events.order_by('name')

        coordinator_ids = set()
        for ev in enrolled_events:
            if ev.created_by_id:
                coordinator_ids.add(ev.created_by_id)
            for org in ev.organizers.all():
                coordinator_ids.add(org.id)
            for co_org in ev.co_organizers.all():
                coordinator_ids.add(co_org.id)

        user_team_ids = TeamMembership.objects.filter(user=user, status='Joined').values_list('team_id', flat=True)
        teammate_ids = set(TeamMembership.objects.filter(
            team_id__in=user_team_ids,
            status='Joined'
        ).exclude(user__isnull=True).values_list('user_id', flat=True))

        allowed_user_ids = coordinator_ids | teammate_ids | active_user_ids
        allowed_user_ids.discard(user.id)
        all_users = User.objects.filter(pk__in=allowed_user_ids).order_by('username')
        contact_list_title = "My Event Coordinators & Teammates"
        contact_metric_label = "My Contacts"

    # 3. Calculate unread message counts for each user in active chats
    unread_counts = {}
    for chat_user in active_chats:
        unread_counts[chat_user.id] = Message.objects.filter(sender=chat_user, recipient=user, is_read=False).count()

    return {
        'all_users': all_users,
        'all_events': all_events,
        'active_chats': active_chats,
        'unread_counts': unread_counts,
        'contact_list_title': contact_list_title,
        'contact_metric_label': contact_metric_label,
    }

@login_required
def chat_dashboard(request):
    sidebar_data = get_chat_sidebar_data(request.user)
    unread_counts = sidebar_data.get('unread_counts', {})
    total_unread = sum(unread_counts.values()) if unread_counts else 0
    context = {
        **sidebar_data,
        'active_tab': 'dashboard',
        'total_unread': total_unread,
    }
    return render(request, 'chat/chat_dashboard.html', context)

@login_required
def direct_chat_view(request, user_id):
    User = get_user_model()
    recipient = get_object_or_404(User, pk=user_id)

    if not can_user_dm_recipient(request.user, recipient):
        raise PermissionDenied("Access Denied: You can only message event coordinators, team members, or active contacts.")

    # Retrieve messages between the two users
    messages_list = Message.objects.filter(
        Q(sender=request.user, recipient=recipient) |
        Q(sender=recipient, recipient=request.user)
    ).order_by('created_at')

    # Mark incoming messages as read
    Message.objects.filter(sender=recipient, recipient=request.user, is_read=False).update(is_read=True)

    sidebar_data = get_chat_sidebar_data(request.user)
    context = {
        **sidebar_data,
        'recipient': recipient,
        'messages_list': messages_list,
        'active_tab': 'direct',
        'active_chat_user_id': recipient.id,
    }
    return render(request, 'chat/direct_chat.html', context)

@login_required
def event_chat_view(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    if not check_event_chat_permission(request.user, event):
        raise PermissionDenied("Access Denied: You are not registered for this event.")

    # Retrieve event group chat messages
    messages_list = Message.objects.filter(event=event).order_by('created_at')

    # Map of member emails to their roles
    members_map = {m.email.lower(): m.role for m in Member.objects.filter(event=event) if m.email}

    # Attach role to each message's sender
    for msg in messages_list:
        email = msg.sender.email.lower() if msg.sender.email else ""
        msg.sender_role = members_map.get(email, None)

    # Check if current user is registered as a member for the event (using user's email)
    member_record = Member.objects.filter(event=event, email__iexact=request.user.email).first() if request.user.email else None
    member_role = member_record.role if member_record else None

    sidebar_data = get_chat_sidebar_data(request.user)
    context = {
        **sidebar_data,
        'event': event,
        'messages_list': messages_list,
        'member_role': member_role,
        'active_tab': 'event',
        'active_event_id': event.id,
    }
    return render(request, 'chat/event_chat.html', context)

@login_required
def send_direct_message(request, user_id):
    if request.method == 'POST':
        User = get_user_model()
        recipient = get_object_or_404(User, pk=user_id)
        if not can_user_dm_recipient(request.user, recipient):
            raise PermissionDenied("Access Denied: You can only message event coordinators, team members, or active contacts.")
        content = request.POST.get('content', '').strip()
        if content:
            Message.objects.create(sender=request.user, recipient=recipient, content=content)
    return redirect('direct_chat', user_id=user_id)

@login_required
def send_event_message(request, event_id):
    if request.method == 'POST':
        event = get_object_or_404(Event, pk=event_id)
        if not check_event_chat_permission(request.user, event):
            raise PermissionDenied("Access Denied: You are not registered for this event.")
        content = request.POST.get('content', '').strip()
        if len(content) > 2000:
            err_msg = "Message exceeds the maximum allowed limit of 2000 characters."
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'error': err_msg}, status=400)
            messages.error(request, err_msg)
            return redirect('event_chat', event_id=event_id)

        if content:
            msg = Message.objects.create(sender=request.user, event=event, content=content)
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'success', 'message_id': msg.id})
    return redirect('event_chat', event_id=event_id)

@login_required
def get_event_chat_messages(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    if not check_event_chat_permission(request.user, event):
        raise PermissionDenied("Access Denied: You are not registered for this event.")

    after_id = request.GET.get('after_id')
    query = Message.objects.filter(event=event)
    if after_id and after_id.isdigit():
        query = query.filter(id__gt=int(after_id))

    messages_list = query.order_by('created_at')
    members_map = {m.email.lower(): m.role for m in Member.objects.filter(event=event) if m.email}

    data = []
    for msg in messages_list:
        email = msg.sender.email.lower() if msg.sender.email else ""
        profile = getattr(msg.sender, 'profile', None)
        photo_url = profile.profile_photo.url if (profile and profile.profile_photo) else None
        data.append({
            'id': msg.id,
            'sender_id': msg.sender.id,
            'sender_username': msg.sender.username,
            'sender_role': members_map.get(email, None),
            'photo_url': photo_url,
            'is_self': msg.sender_id == request.user.id,
            'content': msg.content,
            'time_str': msg.created_at.strftime('%I:%M %p').lstrip('0'),
        })

    return JsonResponse({'messages': data})


@login_required
def mark_messages_read(request, user_id):
    User = get_user_model()
    sender = get_object_or_404(User, pk=user_id)
    Message.objects.filter(sender=sender, recipient=request.user, is_read=False).update(is_read=True)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        from django.http import JsonResponse
        return JsonResponse({'status': 'success'})
    return redirect('direct_chat', user_id=user_id)

# ==========================================================================
# VENUE CRUD VIEWS
# ==========================================================================

@login_required
def venue_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view venues.")
    venues = Venue.objects.filter(is_active=True).order_by('name')
    
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"venues_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Venue Name', 'Location/Address', 'Capacity', 'Status']
        
        rows = []
        for v in venues:
            rows.append([
                v.name,
                v.location,
                v.capacity,
                v.status
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Venues Directory Report",
                headers=headers,
                data=rows,
                col_widths=[150, 200, 80, 110],
                landscape_mode=False,
                user=request.user.username,
                total_records=len(venues)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'venue/venue_list.html', {'venues': venues})

@login_required
def venue_details(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view venue details.")
    venue = get_object_or_404(Venue, pk=pk)
    associated_events = venue.events.all().order_by('start_date')
    return render(request, 'venue/venue_details.html', {
        'venue': venue,
        'associated_events': associated_events
    })

@login_required
def create_venue(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can create venues.")
    if request.method == 'POST':
        form = VenueForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Venue Created Successfully")
            return redirect('venue_list')
    else:
        form = VenueForm()
    return render(request, 'venue/create_venue.html', {'form': form})

@login_required
def edit_venue(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit venues.")
    venue = get_object_or_404(Venue, pk=pk)
    if request.method == 'POST':
        form = VenueForm(request.POST, request.FILES, instance=venue)
        if form.is_valid():
            form.save()
            messages.success(request, "Venue Updated Successfully")
            return redirect('venue_list')
    else:
        form = VenueForm(instance=venue)
    return render(request, 'venue/edit_venue.html', {'form': form, 'venue': venue})

@login_required
def delete_venue(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete venues.")
    venue = get_object_or_404(Venue, pk=pk)
    if request.method == 'POST':
        venue.is_active = False
        venue.save()
        messages.success(request, "Venue Archived Successfully")
        return redirect('venue_list')
    return render(request, 'venue/delete_venue.html', {'venue': venue})


# ==========================================================================
# RESOURCE CRUD & ALLOCATION VIEWS
# ==========================================================================

@login_required
def resource_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view resources.")
    resources = Resource.objects.filter(is_active=True).order_by('name')
    from django.db.models import Sum
    for resource in resources:
        allocations_sum = ResourceAllocation.objects.filter(
            resource=resource,
            event__status__in=['Active', 'Pending']
        ).aggregate(Sum('allocated_quantity'))['allocated_quantity__sum'] or 0
        resource.allocated_count = allocations_sum
        resource.available_count = max(0, resource.total_quantity - allocations_sum)

    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"resources_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Resource Name', 'Total Quantity', 'Allocated Quantity', 'Available Quantity', 'Type']
        
        rows = []
        for r in resources:
            rows.append([
                r.name,
                r.total_quantity,
                r.allocated_count,
                r.available_count,
                r.resource_type
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Inventory Resources Report",
                headers=headers,
                data=rows,
                col_widths=[150, 90, 90, 90, 110],
                landscape_mode=False,
                user=request.user.username,
                total_records=len(resources)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    profile = getattr(request.user, 'profile', None)
    user_role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')
    if request.user.is_superuser or user_role == 'admin':
        allocations = ResourceAllocation.objects.all().order_by('-allocated_at')
    else:
        allocations = ResourceAllocation.objects.filter(
            Q(event__created_by=request.user) | Q(event__co_organizers=request.user) | Q(event__organizers=request.user)
        ).distinct().order_by('-allocated_at')
    return render(request, 'resource/resource_list.html', {
        'resources': resources,
        'allocations': allocations
    })

@login_required
def create_resource(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can create resources.")
    if request.method == 'POST':
        form = ResourceForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Resource Created Successfully")
            return redirect('resource_list')
    else:
        form = ResourceForm()
    return render(request, 'resource/create_resource.html', {'form': form})

@login_required
def edit_resource(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit resources.")
    resource = get_object_or_404(Resource, pk=pk)
    if request.method == 'POST':
        form = ResourceForm(request.POST, request.FILES, instance=resource)
        if form.is_valid():
            form.save()
            messages.success(request, "Resource Updated Successfully")
            return redirect('resource_list')
    else:
        form = ResourceForm(instance=resource)
    return render(request, 'resource/edit_resource.html', {'form': form, 'resource': resource})

@login_required
def delete_resource(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete resources.")
    resource = get_object_or_404(Resource, pk=pk)
    if request.method == 'POST':
        resource.delete()
        messages.success(request, "Resource Deleted Successfully")
        return redirect('resource_list')
    return render(request, 'resource/delete_resource.html', {'resource': resource})

@login_required
def allocate_resource(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can allocate resources.")
    if request.method == 'POST':
        form = ResourceAllocationForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Resource Allocated Successfully")
            return redirect('resource_list')
    else:
        form = ResourceAllocationForm(user=request.user)
    return render(request, 'resource/allocate_resource.html', {'form': form})

@login_required
def delete_allocation(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can remove resource allocations.")
    allocation = get_object_or_404(ResourceAllocation, pk=pk)
    if not user_can_manage_event(request.user, allocation.event):
        raise PermissionDenied("You do not have permission to remove this resource allocation.")
    if request.method == 'POST':
        allocation.delete()
        messages.success(request, "Resource Allocation Removed Successfully")
        return redirect('resource_list')
    return render(request, 'category/delete-category.html', {
        'delete_allocation_flag': True,
        'allocation': allocation
    })


# ==========================================================================
# SPONSOR CRUD VIEWS
# ==========================================================================

@login_required
def sponsor_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view sponsors.")
    sponsors = Sponsor.objects.filter(is_active=True).order_by('name')
    
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"sponsors_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Sponsor Name', 'Sponsorship Level', 'Contribution Amount (₹)', 'Contact Person']
        
        rows = []
        for s in sponsors:
            rows.append([
                s.name,
                s.sponsorship_level,
                float(s.contribution_amount) if s.contribution_amount else 0.0,
                s.contact_person or 'N/A'
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Event Sponsors Directory",
                headers=headers,
                data=rows,
                col_widths=[150, 110, 110, 130],
                landscape_mode=False,
                user=request.user.username,
                total_records=len(sponsors)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'sponsor/sponsor_list.html', {'sponsors': sponsors})

@login_required
def create_sponsor(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can register sponsors.")
    if request.method == 'POST':
        form = SponsorForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Sponsor Registered Successfully")
            return redirect('sponsor_list')
    else:
        form = SponsorForm()
    return render(request, 'sponsor/create_sponsor.html', {'form': form})

@login_required
def edit_sponsor(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit sponsors.")
    sponsor = get_object_or_404(Sponsor, pk=pk)
    if request.method == 'POST':
        form = SponsorForm(request.POST, request.FILES, instance=sponsor)
        if form.is_valid():
            form.save()
            messages.success(request, "Sponsor Updated Successfully")
            return redirect('sponsor_list')
    else:
        form = SponsorForm(instance=sponsor)
    return render(request, 'sponsor/edit_sponsor.html', {'form': form, 'sponsor': sponsor})

@login_required
def delete_sponsor(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete sponsors.")
    sponsor = get_object_or_404(Sponsor, pk=pk)
    if request.method == 'POST':
        sponsor.delete()
        messages.success(request, "Sponsor Deleted Successfully")
        return redirect('sponsor_list')
    return render(request, 'category/delete-category.html', {
        'delete_sponsor_flag': True,
        'sponsor': sponsor
    })



# ==========================================================================
# VENDOR & CONTRACT CRUD VIEWS
# ==========================================================================

def _user_can_manage_vendor(user, vendor):
    if not user or not user.is_authenticated:
        return False
    if getattr(user, 'is_superuser', False):
        return True
    profile = getattr(user, 'profile', None)
    user_role = profile.role if profile else ('organizer' if user.is_staff else 'participant')
    if user_role == 'admin':
        return True
    if vendor.created_by == user or vendor.created_by_id == user.id:
        return True
    # If user manages an event associated with this vendor through a contract
    if vendor.contracts.filter(
        Q(event__created_by=user) | Q(event__co_organizers=user) | Q(event__organizers=user)
    ).exists():
        return True
    return False

@login_required
def vendor_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view vendors.")
    
    profile = getattr(request.user, 'profile', None)
    user_role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')
    if request.user.is_superuser or user_role == 'admin':
        vendors = Vendor.objects.filter(is_active=True).order_by('name')
    else:
        vendors = Vendor.objects.filter(
            Q(contracts__event__created_by=request.user) |
            Q(contracts__event__co_organizers=request.user) |
            Q(contracts__event__organizers=request.user) |
            Q(created_by=request.user),
            is_active=True
        ).distinct().order_by('name')
    
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"vendors_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Vendor Name', 'Contact Person', 'Email', 'Phone', 'Service Type']
        
        rows = []
        for v in vendors:
            rows.append([
                v.name,
                v.contact_person or 'N/A',
                v.email or 'N/A',
                v.phone or 'N/A',
                v.service_type or 'N/A'
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Service Vendors Registry",
                headers=headers,
                data=rows,
                col_widths=[120, 100, 130, 90, 100],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(vendors)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'vendor/vendor_list.html', {'vendors': vendors})

@login_required
def create_vendor(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can register vendors.")
    if request.method == 'POST':
        form = VendorForm(request.POST)
        if form.is_valid():
            vendor = form.save(commit=False)
            vendor.created_by = request.user
            vendor.save()
            messages.success(request, "Vendor Registered Successfully")
            return redirect('vendor_list')
    else:
        form = VendorForm()
    return render(request, 'vendor/create_vendor.html', {'form': form})

@login_required
def edit_vendor(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit vendors.")
    vendor = get_object_or_404(Vendor, pk=pk)
    if not _user_can_manage_vendor(request.user, vendor):
        raise PermissionDenied("You do not have permission to edit this vendor.")
    if request.method == 'POST':
        form = VendorForm(request.POST, instance=vendor)
        if form.is_valid():
            form.save()
            messages.success(request, "Vendor Updated Successfully")
            return redirect('vendor_list')
    else:
        form = VendorForm(instance=vendor)
    return render(request, 'vendor/edit_vendor.html', {'form': form, 'vendor': vendor})

@login_required
def delete_vendor(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete vendors.")
    vendor = get_object_or_404(Vendor, pk=pk)
    if not _user_can_manage_vendor(request.user, vendor):
        raise PermissionDenied("You do not have permission to delete this vendor.")
    if request.method == 'POST':
        vendor.is_active = False
        vendor.save()
        messages.success(request, "Vendor Archived Successfully")
        return redirect('vendor_list')
    return render(request, 'vendor/delete_vendor.html', {'vendor': vendor})

@login_required
def contract_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view contracts.")
    profile = getattr(request.user, 'profile', None)
    user_role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')
    if request.user.is_superuser or user_role == 'admin':
        contracts = Contract.objects.all().select_related('vendor', 'event').order_by('-created_at')
    else:
        contracts = Contract.objects.filter(
            Q(event__created_by=request.user) |
            Q(event__co_organizers=request.user) |
            Q(event__organizers=request.user)
        ).distinct().select_related('vendor', 'event').order_by('-created_at')
    
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"contracts_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Vendor Name', 'Associated Event', 'Contract Cost (₹)', 'Status', 'Start Date', 'End Date']
        
        rows = []
        for c in contracts:
            rows.append([
                c.vendor.name,
                c.event.name,
                float(c.contract_amount),
                c.status,
                c.start_date.strftime('%Y-%m-%d'),
                c.end_date.strftime('%Y-%m-%d')
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Vendor Contracts Report",
                headers=headers,
                data=rows,
                col_widths=[120, 150, 90, 70, 70, 70],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(contracts)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'contract/contract_list.html', {'contracts': contracts})

@login_required
def create_contract(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can manage contracts.")
    if request.method == 'POST':
        form = ContractForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            contract = form.save(commit=False)
            contract.created_by = request.user
            contract.save()
            messages.success(request, "Contract Created Successfully")
            return redirect('contract_list')
    else:
        form = ContractForm(user=request.user)
    return render(request, 'contract/create_contract.html', {'form': form})

@login_required
def edit_contract(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can edit contracts.")
    contract = get_object_or_404(Contract, pk=pk)
    if not user_can_manage_event(request.user, contract.event):
        raise PermissionDenied("You do not have permission to edit contracts for this event.")
    if request.method == 'POST':
        form = ContractForm(request.POST, request.FILES, instance=contract, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Contract Updated Successfully")
            return redirect('contract_list')
    else:
        form = ContractForm(instance=contract, user=request.user)
    return render(request, 'contract/edit_contract.html', {'form': form, 'contract': contract})

@login_required
def delete_contract(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete contracts.")
    contract = get_object_or_404(Contract, pk=pk)
    if not user_can_manage_event(request.user, contract.event):
        raise PermissionDenied("You do not have permission to delete contracts for this event.")
    if request.method == 'POST':
        contract.delete()
        messages.success(request, "Contract Deleted Successfully")
        return redirect('contract_list')
    return render(request, 'category/delete-category.html', {
        'delete_contract_flag': True,
        'contract': contract
    })


# ==========================================================================
# BUDGET & EXPENSE CRUD VIEWS
# ==========================================================================

@login_required
def budget_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view budgets.")
    profile = getattr(request.user, 'profile', None)
    user_role = profile.role if profile else ('organizer' if request.user.is_staff else 'participant')
    if request.user.is_superuser or user_role == 'admin':
        budgets = Budget.objects.all().select_related('event').order_by('event__start_date')
    else:
        budgets = Budget.objects.filter(
            Q(event__created_by=request.user) |
            Q(event__co_organizers=request.user) |
            Q(event__organizers=request.user)
        ).distinct().select_related('event').order_by('event__start_date')

    from django.db.models import Sum
    for b in budgets:
        b.total_spent = b.expenses.filter(approved=True).aggregate(Sum('amount'))['amount__sum'] or 0
        b.total_pending = b.expenses.filter(approved=False).aggregate(Sum('amount'))['amount__sum'] or 0
        b.remaining = b.total_amount - b.total_spent
        b.is_over_budget = b.total_spent > b.total_amount
        b.over_amount = b.total_spent - b.total_amount if b.is_over_budget else 0
        b.spent_percent = int((b.total_spent / b.total_amount) * 100) if b.total_amount > 0 else 0
        b.pending_percent = int((b.total_pending / b.total_amount) * 100) if b.total_amount > 0 else 0
        
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"budgets_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Event Name', 'Total Budget (₹)', 'Total Spent (₹)', 'Total Pending (₹)', 'Remaining Balance (₹)', 'Spent %']
        
        rows = []
        for b in budgets:
            rows.append([
                b.event.name,
                float(b.total_amount),
                float(b.total_spent),
                float(b.total_pending),
                float(b.remaining),
                f"{b.spent_percent}%"
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Financial Budgets Summary Report",
                headers=headers,
                data=rows,
                col_widths=[180, 80, 80, 80, 80, 60],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(budgets)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'budget/budget_list.html', {'budgets': budgets})

@login_required
def budget_details(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view budget details.")
    budget = get_object_or_404(Budget, pk=pk)
    if not user_can_manage_event(request.user, budget.event):
        raise PermissionDenied("You do not have permission to view this budget.")
    expenses = budget.expenses.all().order_by('-created_at')
    from django.db.models import Sum
    total_spent = budget.expenses.filter(approved=True).aggregate(Sum('amount'))['amount__sum'] or 0
    total_pending = budget.expenses.filter(approved=False).aggregate(Sum('amount'))['amount__sum'] or 0
    remaining = budget.total_amount - total_spent
    is_over_budget = total_spent > budget.total_amount
    over_amount = total_spent - budget.total_amount if is_over_budget else 0
    spent_percent = int((total_spent / budget.total_amount) * 100) if budget.total_amount > 0 else 0
    pending_percent = int((total_pending / budget.total_amount) * 100) if budget.total_amount > 0 else 0
    return render(request, 'budget/budget_details.html', {
        'budget': budget,
        'expenses': expenses,
        'total_spent': total_spent,
        'total_pending': total_pending,
        'remaining': remaining,
        'is_over_budget': is_over_budget,
        'over_amount': over_amount,
        'spent_percent': spent_percent,
        'pending_percent': pending_percent
    })

@login_required
def create_budget(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can create budgets.")
    if request.method == 'POST':
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            budget = form.save(commit=False)
            budget.created_by = request.user
            budget.save()
            messages.success(request, "Budget Created Successfully")
            return redirect('budget_list')
    else:
        form = BudgetForm(user=request.user)
    return render(request, 'budget/create_budget.html', {'form': form})

@login_required
def delete_budget(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete budgets.")
    budget = get_object_or_404(Budget, pk=pk)
    if not user_can_manage_event(request.user, budget.event):
        raise PermissionDenied("You do not have permission to delete this budget.")
    if request.method == 'POST':
        budget.delete()
        messages.success(request, "Budget Deleted Successfully")
        return redirect('budget_list')
    return render(request, 'category/delete-category.html', {
        'delete_budget_flag': True,
        'budget': budget
    })

@login_required
def create_expense(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can log expenses.")
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.created_by = request.user
            expense.save()
            budget = expense.budget
            from django.db.models import Sum
            total_spent = budget.expenses.filter(approved=True).aggregate(Sum('amount'))['amount__sum'] or 0
            if total_spent > budget.total_amount:
                overshoot = total_spent - budget.total_amount
                messages.warning(request, f"Expense Logged. Note: Approved expenses exceed the allocated budget cap by ₹{overshoot}.")
            else:
                messages.success(request, "Expense Logged Successfully")
            return redirect('budget_details', pk=budget.id)
    else:
        budget_id = request.GET.get('budget')
        initial_data = {}
        if budget_id:
            budget = get_object_or_404(Budget, pk=budget_id)
            if not user_can_manage_event(request.user, budget.event):
                raise PermissionDenied("You do not have permission to log expenses for this event's budget.")
            initial_data['budget'] = budget_id
        form = ExpenseForm(initial=initial_data, user=request.user)
    return render(request, 'budget/create_expense.html', {'form': form})

@login_required
def approve_expense(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can authorize expenses.")
    expense = get_object_or_404(Expense, pk=pk)
    if not user_can_manage_event(request.user, expense.budget.event):
        raise PermissionDenied("You do not have permission to authorize expenses for this event.")
    expense.approved = True
    expense.save()
    messages.success(request, "Expense Approved & Authorized Successfully")
    return redirect('budget_details', pk=expense.budget.id)

@login_required
def delete_expense(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can delete expenses.")
    expense = get_object_or_404(Expense, pk=pk)
    if not user_can_manage_event(request.user, expense.budget.event):
        raise PermissionDenied("You do not have permission to delete expenses for this event.")
    budget_id = expense.budget.id
    if request.method == 'POST':
        expense.delete()
        messages.success(request, "Expense Deleted Successfully")
        return redirect('budget_details', pk=budget_id)
    return render(request, 'category/delete-category.html', {
        'delete_expense_flag': True,
        'expense': expense
    })


# ==========================================================================
# GLOBAL SEARCH API
# ==========================================================================

@login_required
def global_search(request):
    """Live search endpoint — returns JSON results for navbar & command palette."""
    query = request.GET.get('q', '').strip()
    results = []

    if len(query) >= 2:
        # Events
        events = Event.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        ).select_related('category', 'venue')
        event_count = 0
        for e in events:
            if e.status == Event.EventStatus.PENDING and not can_manage_event(request.user, e):
                continue
            if e.visibility == Event.Visibility.PRIVATE and not (can_manage_event(request.user, e) or e.members.filter(user=request.user).exists()):
                continue
            results.append({
                'type': 'Event',
                'icon': 'bi-calendar-event-fill',
                'title': e.name,
                'subtitle': f"{e.category.name} · {e.status}",
                'url': f'/event/{e.pk}/',
            })
            event_count += 1
            if event_count >= 5:
                break

        # Members
        members = Member.objects.filter(
            Q(name__icontains=query) | Q(email__icontains=query) | Q(department__icontains=query)
        )[:4]
        for m in members:
            results.append({
                'type': 'Member',
                'icon': 'bi-person-fill',
                'title': m.name,
                'subtitle': f"{m.department} · {m.year}",
                'url': f'/member/{m.pk}/',
            })

        # Categories
        categories = Category.objects.filter(
            Q(name__icontains=query) | Q(code__icontains=query)
        )[:3]
        for c in categories:
            results.append({
                'type': 'Category',
                'icon': 'bi-tags-fill',
                'title': c.name,
                'subtitle': f"Code: {c.code} · {c.status}",
                'url': f'/category/{c.pk}/',
            })

        # Venues
        venues = Venue.objects.filter(
            Q(name__icontains=query) | Q(location__icontains=query)
        )[:3]
        for v in venues:
            results.append({
                'type': 'Venue',
                'icon': 'bi-geo-alt-fill',
                'title': v.name,
                'subtitle': f"{v.location} · Cap: {v.capacity}",
                'url': f'/venue/{v.pk}/',
            })

    return JsonResponse({'query': query, 'results': results, 'count': len(results)})

@csrf_exempt
@login_required
def update_preferences_api(request):
    if request.method == 'POST':
        import json
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON body.'}, status=400)

        # Get or create UserProfile
        from .models import UserProfile
        profile, _ = UserProfile.objects.get_or_create(user=request.user)

        # Update styling options if present
        if 'theme' in data:
            theme = data['theme'].strip().lower()
            if theme in dict(UserProfile.THEME_CHOICES):
                profile.theme_preference = theme
        if 'accent' in data:
            accent = data['accent'].strip().lower()
            if accent in dict(UserProfile.ACCENT_CHOICES):
                profile.accent_color = accent
        if 'font' in data:
            font = data['font'].strip().lower()
            if font in dict(UserProfile.FONT_CHOICES):
                profile.font = font
        if 'border_radius' in data:
            radius = data['border_radius'].strip().lower()
            if radius in dict(UserProfile.BORDER_RADIUS_CHOICES):
                profile.border_radius = radius
        if 'compact' in data:
            profile.compact_mode = bool(data['compact'])
        if 'animations' in data:
            profile.animations_enabled = bool(data['animations'])
        if 'reduced_motion' in data:
            profile.reduced_motion = bool(data['reduced_motion'])

        # Save profile preferences
        profile.save()
        try:
            from django.core.cache import cache
            cache.delete(f'user_prefs_ctx_{request.user.pk}')
        except Exception:
            pass
        return JsonResponse({'status': 'success', 'message': 'Preferences saved successfully.'})
    return JsonResponse({'status': 'error', 'message': 'Invalid HTTP request method.'}, status=405)


# ==========================================================================
# PHASE 3: ATTENDEE & TICKET SYSTEM VIEWS
# ==========================================================================

@login_required
def registration_success(request, ticket_uuid):
    ticket = get_object_or_404(Ticket, uuid=ticket_uuid)
    # Security: check if requesting user is staff, organizer of the event, or owner of the ticket
    is_authorized = (
        request.user.is_staff or
        ticket.event.organizers.filter(pk=request.user.pk).exists() or
        ticket.member.user == request.user or
        ticket.member.email.lower() == request.user.email.lower()
    )
    if not is_authorized:
        raise PermissionDenied("You do not have permission to view this registration ticket.")
    return render(request, 'event/registration-success.html', {
        'ticket': ticket,
        'member': ticket.member,
        'event': ticket.event
    })

@login_required
def ticket_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view the ticket directory.")
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    tickets = Ticket.objects.all().select_related('member', 'event').order_by('-issue_date')
    if query:
        tickets = tickets.filter(
            Q(ticket_number__icontains=query) |
            Q(member__name__icontains=query) |
            Q(member__email__icontains=query) |
            Q(member__registration_number__icontains=query) |
            Q(uuid__icontains=query)
        )
    if status_filter:
        tickets = tickets.filter(status=status_filter)
        
    # Export Handling
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"tickets_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Ticket ID', 'Attendee Name', 'Registered Event', 'Issue Date', 'Status']
        
        rows = []
        for ticket in tickets:
            rows.append([
                ticket.ticket_number,
                ticket.member.name,
                ticket.event.name,
                ticket.issue_date.strftime('%Y-%m-%d %H:%M') if ticket.issue_date else 'N/A',
                ticket.status
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Tickets & Access Passes Directory",
                headers=headers,
                data=rows,
                col_widths=[120, 120, 150, 90, 60],
                landscape_mode=False,
                user=request.user.username,
                total_records=len(tickets)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response
            
    return render(request, 'ticket/ticket-list.html', {
        'tickets': tickets,
        'query': query,
        'status_filter': status_filter
    })

@login_required
def ticket_details(request, uuid_val):
    # Retrieve ticket
    ticket = get_object_or_404(Ticket, uuid=uuid_val)
    # Check permissions
    is_staff = request.user.is_staff
    is_org = ticket.event.organizers.filter(pk=request.user.pk).exists()
    is_authorized = (
        is_staff or
        is_org or
        ticket.member.user == request.user or
        ticket.member.email.lower() == request.user.email.lower()
    )
    if not is_authorized:
        raise PermissionDenied("You do not have permission to view this ticket details.")
    return render(request, 'ticket/ticket-details.html', {
        'ticket': ticket,
        'is_manager': (is_staff or is_org)
    })

@login_required
def reset_ticket_checkin(request, uuid_val):
    ticket = get_object_or_404(Ticket, uuid=uuid_val)
    is_authorized = (
        request.user.is_staff or
        ticket.event.organizers.filter(pk=request.user.pk).exists()
    )
    if not is_authorized:
        raise PermissionDenied("You do not have permission to reset this ticket.")
    
    if request.method == 'POST':
        from .models import Attendance
        # 1. Delete associated attendance record(s)
        Attendance.objects.filter(member=ticket.member, event=ticket.event).delete()
        
        # 2. Reset member check-in timestamp
        ticket.member.check_in_time = None
        ticket.member.save(update_fields=['check_in_time'])
        
        # 3. Set ticket status back to Active
        ticket.status = Ticket.TicketStatus.ACTIVE
        ticket.save(update_fields=['status'])
        
        messages.success(request, f"Check-in for {ticket.member.name} has been successfully reset. The ticket is now active again.")
    return redirect('ticket_details', uuid_val=ticket.uuid)


@login_required
def download_ticket_pdf(request, uuid_val):
    from django.http import HttpResponse, Http404
    ticket = get_object_or_404(Ticket, uuid=uuid_val)
    is_authorized = (
        request.user.is_staff or
        ticket.event.organizers.filter(pk=request.user.pk).exists() or
        ticket.member.user == request.user or
        ticket.member.email.lower() == request.user.email.lower()
    )
    if not is_authorized:
        raise PermissionDenied("You do not have permission to download this ticket.")
    
    if not ticket.pdf_file:
        generate_ticket_pdf(ticket)
        ticket.save()
        
    try:
        response = HttpResponse(ticket.pdf_file.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="ticket_{ticket.ticket_number}.pdf"'
        return response
    except Exception:
        raise Http404("PDF Ticket file not found.")

@login_required
def attendance_list(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only staff members can view attendance rosters.")
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    attendance_records = Attendance.objects.all().select_related('event', 'member', 'verified_by').order_by('-check_in_time')
    if query:
        attendance_records = attendance_records.filter(
            Q(member__name__icontains=query) |
            Q(event__name__icontains=query) |
            Q(member__email__icontains=query)
        )
    if status_filter:
        attendance_records = attendance_records.filter(status=status_filter)
        
    # Export trigger
    export_type = request.GET.get('export')
    if export_type in ['csv', 'pdf']:
        check_export_permission(request)
        
        filename_base = f"attendance_report_{timezone.now().strftime('%Y-%m-%d')}"
        headers = ['Event', 'Attendee Name', 'Email', 'Check-In Time', 'Status', 'Verified By', 'Device']
        
        rows = []
        for record in attendance_records:
            rows.append([
                record.event.name,
                record.member.name,
                record.member.email,
                record.check_in_time.strftime('%Y-%m-%d %H:%M:%S') if record.check_in_time else 'N/A',
                record.status,
                record.verified_by.username if record.verified_by else 'System',
                record.verification_device or 'Unknown'
            ])
            
        if export_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.csv"'
            write_csv_with_bom(response, headers, rows)
            return response
        elif export_type == 'pdf':
            pdf_buffer = generate_pdf_report(
                title="Attendance Roster Report",
                headers=headers,
                data=rows,
                col_widths=[120, 100, 120, 100, 60, 80, 80],
                landscape_mode=True,
                user=request.user.username,
                total_records=len(attendance_records)
            )
            response = HttpResponse(pdf_buffer.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename_base}.pdf"'
            return response

    return render(request, 'attendance/attendance-list.html', {
        'attendance_records': attendance_records,
        'query': query,
        'status_filter': status_filter
    })

@login_required
def qr_scanner_view(request):
    # Only staff or designated organizers can access the scanner
    if not request.user.is_staff:
        # Check if the user is organizer of at least one event
        if not Event.objects.filter(organizers=request.user).exists():
            raise PermissionDenied("Only event coordinators and staff can access the check-in scanner.")
    return render(request, 'event/qr-scanner.html')

# ==========================================================================
# PHASE 3: ATTENDEE & TICKET SYSTEM APIs
# ==========================================================================

@login_required
def api_register_list(request):
    # REST API listing registrations for organizers
    if not request.user.is_staff and not Event.objects.filter(organizers=request.user).exists():
        return JsonResponse({'error': 'Unauthorized'}, status=403)
        
    members = Member.objects.all().order_by('-registration_date')
    event_id = request.GET.get('event_id')
    if event_id:
        members = members.filter(event_id=event_id)
        
    data = []
    for m in members:
        data.append({
            'id': m.id,
            'name': m.name,
            'email': m.email,
            'department': m.department,
            'role': m.role,
            'status': m.status,
            'registration_number': m.registration_number,
        })
    return JsonResponse(data, safe=False)

@login_required
def api_checkin(request):
    import json
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Only POST method is allowed'}, status=405)
        
    # Permission validation
    is_staff_or_organizer = request.user.is_staff or Event.objects.filter(organizers=request.user).exists()
    if not is_staff_or_organizer:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)
        
    try:
        data = json.loads(request.body)
        ticket_uuid = data.get('uuid')
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON body'}, status=400)
        
    if not ticket_uuid:
        return JsonResponse({'status': 'error', 'message': 'Missing ticket UUID'}, status=400)
        
    try:
        ticket = Ticket.objects.select_related('member', 'event').get(uuid=ticket_uuid)
    except Ticket.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Invalid ticket. Access Denied.'}, status=404)
        
    # Validate ticket status
    if ticket.status == Ticket.TicketStatus.USED:
        # Fetch checkin record details to be extra helpful
        checkin_time_str = "Unknown"
        attendance = Attendance.objects.filter(member=ticket.member, event=ticket.event).first()
        if attendance:
            checkin_time_str = attendance.check_in_time.strftime('%I:%M %p, %d %b %Y')
        return JsonResponse({
            'status': 'error', 
            'message': f'Ticket already used! Checked in at {checkin_time_str}.',
            'member_name': ticket.member.name,
            'event_name': ticket.event.name
        }, status=400)
        
    if ticket.status == Ticket.TicketStatus.CANCELLED:
        return JsonResponse({'status': 'error', 'message': 'Ticket has been cancelled.'}, status=400)
        
    # Expired check
    if ticket.expiry_date and ticket.expiry_date < timezone.now():
        return JsonResponse({'status': 'error', 'message': 'Ticket has expired.'}, status=400)
        
    # Check-in processing
    ticket.status = Ticket.TicketStatus.USED
    ticket.save(update_fields=['status'])
    
    # Log details to Member
    ticket.member.check_in_time = timezone.now()
    ticket.member.save(update_fields=['check_in_time'])
    
    # Create Attendance log record
    attendance = Attendance.objects.create(
        event=ticket.event,
        member=ticket.member,
        check_in_time=timezone.now(),
        status=Attendance.AttendanceStatus.PRESENT,
        verified_by=request.user,
        verification_device='Webcam Scanner'
    )
    
    return JsonResponse({
        'status': 'success',
        'message': 'Check-in successful!',
        'member_name': ticket.member.name,
        'event_name': ticket.event.name,
        'registration_number': ticket.member.registration_number,
        'check_in_time': attendance.check_in_time.strftime('%I:%M %p')
    })

@login_required
def api_attendance_log(request):
    if not request.user.is_staff and not Event.objects.filter(organizers=request.user).exists():
        return JsonResponse({'error': 'Unauthorized'}, status=403)
        
    records = Attendance.objects.all().order_by('-check_in_time')
    event_id = request.GET.get('event_id')
    if event_id:
        records = records.filter(event_id=event_id)
        
    data = []
    for r in records:
        data.append({
            'event_name': r.event.name,
            'member_name': r.member.name,
            'check_in_time': r.check_in_time.strftime('%Y-%m-%d %H:%M:%S'),
            'status': r.status,
            'verified_by': r.verified_by.username if r.verified_by else 'System',
            'device': r.verification_device
        })
    return JsonResponse(data, safe=False)

@login_required
def event_waiting_list(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not request.user.is_staff and not event.organizers.filter(pk=request.user.pk).exists():
        raise PermissionDenied("Only event coordinators and staff can view the waiting list.")
    waiting_members = Member.objects.filter(event=event, status='Pending').order_by('registration_date')
    return render(request, 'event/waiting-list.html', {
        'event': event,
        'waiting_members': waiting_members
    })

@login_required
def promote_waiting_list_member(request, event_id, member_id):
    event = get_object_or_404(Event, pk=event_id)
    if not request.user.is_staff and not event.organizers.filter(pk=request.user.pk).exists():
        raise PermissionDenied("Only event coordinators and staff can promote waitlisted members.")
    member = get_object_or_404(Member, pk=member_id, event=event)
    member.status = 'Active'
    member.save()
    ticket, _ = Ticket.objects.get_or_create(member=member, event=event)
    messages.success(request, f"Attendee '{member.name}' was successfully promoted to Active status.")
    return redirect('event_waiting_list', pk=event_id)




# ==========================================================================
# SYSTEM ERROR VIEWS
# ==========================================================================

def custom_404_view(request, exception):
    return render(request, 'errors/404.html', status=404)

def custom_500_view(request):
    return render(request, 'errors/500.html', status=500)

def custom_403_view(request, exception=None):
    return render(request, 'errors/403.html', status=403)

def custom_400_view(request, exception=None):
    return render(request, 'errors/400.html', status=400)


# ==========================================================================
# AI CHAT ASSISTANT
# ==========================================================================

@login_required
def chat_assistant_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST request required'}, status=400)
    
    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        event_id = data.get('event_id')
    except Exception:
        return JsonResponse({'error': 'Invalid JSON body'}, status=400)
        
    if not message:
        return JsonResponse({'response': "I didn't receive any message. How can I help you today?"})

    user = request.user
    
    # Active registrations
    registered_events = list(Member.objects.filter(user=user, status='Active').values_list('event__name', flat=True))
    
    # Upcoming events
    upcoming_events = Event.objects.filter(is_active=True, status='Active')[:6]
    upcoming_data = []
    for e in upcoming_events:
        upcoming_data.append({
            'id': e.id,
            'name': e.name,
            'category': e.category.name if e.category else 'General',
            'date': str(e.start_date),
            'venue': e.venue.name if e.venue else 'TBD',
            'seats': max(0, e.max_participants - e.members.count()) if e.max_participants else 'Unlimited'
        })
        
    # Active focus event (if user is viewing an event details page)
    focus_event_data = None
    if event_id:
        try:
            curr_e = Event.objects.get(pk=event_id)
            focus_event_data = {
                'name': curr_e.name,
                'description': curr_e.description,
                'category': curr_e.category.name if curr_e.category else 'General',
                'date': str(curr_e.start_date),
                'time': f"{curr_e.start_time} - {curr_e.end_time}",
                'venue': curr_e.venue.name if curr_e.venue else 'TBD',
                'location': curr_e.venue.location if curr_e.venue else 'TBD'
            }
        except Event.DoesNotExist:
            pass

    # Check if Gemini API is available
    api_key = os.environ.get('GEMINI_API_KEY')
    if api_key and not api_key.startswith('your-'):
        try:
            from google import genai
            from google.genai import types as genai_types

            client = genai.Client(api_key=api_key, http_options=genai_types.HttpOptions(timeout=2500))

            system_prompt = (
                "You are the EventOS Assistant, an intelligent and friendly AI concierge for the EventOS Event Management Portal.\n"
                f"The current user is: {user.username} (Email: {user.email}).\n"
                f"User's active event registrations: {', '.join(registered_events) if registered_events else 'None'}.\n"
                f"Platform's upcoming events: {json.dumps(upcoming_data)}.\n"
            )
            if focus_event_data:
                system_prompt += f"The user is currently viewing details for this event: {json.dumps(focus_event_data)}.\n"

            system_prompt += (
                "\nCORE BEHAVIOR & SCOPE RULES:\n"
                "1. ROLE & SPECIALIZATION: You are a dedicated concierge for the EventOS platform, scheduled events, venues, ticketing, and event preparation.\n"
                "2. EVENT-THEMATIC QUERIES: If the user asks topic-specific questions related to an event theme (e.g. fitness/nutrition tips for a gym workshop, coding prerequisites for a hackathon, dress code for a gala dinner, rules for a tournament), provide a concise, practical, and helpful answer. Connect your answer naturally back to the relevant event, preparation tips, or registration links.\n"
                "3. EVENT PLANNING & BRAINSTORMING: You can assist organizers with brainstorming event themes, agendas, icebreaker activities, announcement copy, and vendor/venue ideas.\n"
                "4. OUT-OF-SCOPE DEFLECTION: If the user asks questions completely unrelated to events, workshops, or event planning (e.g., solving generic school math homework, writing non-event computer code, unrelated medical diagnosis, political debates), politely decline and warmly guide them back to EventOS features and event preparation.\n"
                "5. PLATFORM NAVIGATION LINKS: Whenever relevant, recommend platform links formatted in standard Markdown [Link Text](url) with relative paths:\n"
                "   - General Events: [Explore Events](/event/)\n"
                "   - Create Event: [Create Event](/event/create/)\n"
                "   - Calendar Grid: [Event Calendar](/event/calendar/)\n"
                "   - Tickets & Entry: [My Tickets](/tickets/)\n"
                "   - QR Scanner / Check-in: [QR Scanner](/qr-scanner/)\n"
                "   - Specific Event Details: `/event/<id>/` or `/event/<id>/register/`\n"
                "6. TONE: Professional, concise, welcoming, and proactive."
            )

            ai_models = ['gemma-4-26b-a4b-it', 'gemma-4-31b-it', 'gemini-flash-latest', 'gemini-3.6-flash', 'gemini-2.5-flash']
            response_text = None
            for m in ai_models:
                try:
                    res = client.models.generate_content(
                        model=m,
                        contents=message,
                        config=genai_types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            automatic_function_calling=genai_types.AutomaticFunctionCallingConfig(disable=True),
                        )
                    )
                    if res and res.text:
                        response_text = res.text
                        break
                except Exception:
                    continue

            if response_text:
                return JsonResponse({'response': response_text})
            else:
                print(f"\n⚠️  [EVENTOS CHATBOT NOTICE]: All AI models were unreachable or timed out. Handled query with Local Fallback Engine.")
        except Exception as e:
            print(f"\n⚠️  [EVENTOS CHATBOT NOTICE]: AI Chatbot is OFFLINE / API call failed ({e}). Switched to Local Fallback Engine.")
            logger.warning("Gemini AI assistant fallback triggered: %s", str(e))
    else:
        print("\n⚠️  [EVENTOS CHATBOT NOTICE]: GEMINI_API_KEY is not configured in .env. Operating in Local Offline Mode.")

    # Fallback: Local rule-based/keyword matching engine
    fallback_text = get_local_fallback_response(message, user, registered_events, upcoming_data, focus_event_data, event_id)
    return JsonResponse({'response': fallback_text})

def get_local_fallback_response(message, user, registered_events, upcoming_data, focus_event_data, event_id=None):
    msg = message.lower().strip()
    
    # Greeting intents
    if any(greet in msg for greet in ['hi', 'hello', 'hey', 'greetings', 'yo']):
        return (
            f"Hello {user.first_name or user.username}! I am your EventOS Assistant.\n\n"
            "Here is how I can help you today:\n"
            "- **Explore Events:** [Browse all events](/event/) or view the [Event Calendar](/event/calendar/)\n"
            "- **Your Tickets:** Check enrolled events in [My Tickets](/tickets/)\n"
            "- **Create Events:** [Create a new event](/event/create/)\n"
            "- **Ask Questions:** Ask me **'how to register'**, **'show upcoming events'**, or **'how to create event'**!"
        )

    # User Name / Identity intents
    if any(k in msg for k in ['my name', 'who am i', 'what is my name', 'tell me my name', 'my profile', 'my username', 'my email']):
        full_name = f"{user.first_name} {user.last_name}".strip() if user.first_name else user.username
        profile = getattr(user, 'profile', None)
        role = profile.role.capitalize() if profile and hasattr(profile, 'role') else ('Administrator' if user.is_staff else 'Participant')
        return (
            f"### 👤 Your Account Information:\n\n"
            f"- **Name:** {full_name}\n"
            f"- **Username:** @{user.username}\n"
            f"- **Email:** {user.email or 'Not configured'}\n"
            f"- **Role:** {role}\n\n"
            f"You can view and update your details on your **[Profile Page](/profile/)**."
        )

    # How to register intent
    if any(k in msg for k in ['how to register', 'how do i register', 'how can i register', 'registration step', 'steps to register', 'sign up for event', 'register for an event']):
        return (
            "### 🎟️ How to Register for an Event on EventOS:\n\n"
            "1. **Explore Events:** Go to the [Events Directory](/event/) or [Event Calendar](/event/calendar/).\n"
            "2. **Select an Event:** Click on the event card to view the description, schedule, and venue.\n"
            "3. **Click Register:** Click the **'Register / Join Event'** button on the event page.\n"
            "4. **Get Your QR Ticket:** Your registration is instant! You can view and download your entry pass in [My Tickets](/tickets/).\n\n"
            "Ready to browse? [Click here to view upcoming events](/event/)!"
        )

    # How to create event intent
    if any(k in msg for k in ['how to create', 'create an event', 'host an event', 'new event', 'add event']):
        return (
            "### 📅 How to Create a New Event:\n\n"
            "1. Navigate to the **[Create Event](/event/create/)** page.\n"
            "2. Fill in the event title, category, venue, schedule timestamps, and seating capacity.\n"
            "3. Click **'Create Event'** to publish.\n"
            "4. Your event will immediately appear on the [Event Calendar](/event/calendar/) and public listings for attendee registrations!"
        )

    # QR Code & Scanning intent
    if any(k in msg for k in ['qr', 'scanner', 'scan ticket', 'check-in', 'check in', 'entry ticket']):
        return (
            "### 📱 Tickets & QR Check-in System:\n\n"
            "- **Attendees:** Access your unique QR-code admission pass anytime from [My Tickets](/tickets/).\n"
            "- **Event Staff & Volunteers:** Open the [QR Scanner](/qr-scanner/) to scan attendee passes at the venue gate for instant check-in verification."
        )
        
    # List upcoming events intent
    if any(k in msg for k in ['upcoming', 'list event', 'show event', 'active event', 'all events', 'find event']):
        if not upcoming_data:
            return "There are no upcoming active events scheduled at the moment. You can [create an event here](/event/create/)."
        
        resp = "Here are the upcoming events on EventOS:\n\n"
        for ev in upcoming_data:
            resp += f"- **[{ev['name']}](/event/{ev['id']}/)** — {ev['date']} at {ev['venue']} ({ev['seats']} seats left)\n"
        resp += "\nClick on any event name to view details and register!"
        return resp
        
    # User's registrations intent
    if any(k in msg for k in ['my registration', 'registered', 'my events', 'my ticket', 'my seat']):
        if not registered_events:
            return "You are not currently registered for any upcoming events. Explore [upcoming events here](/event/) and sign up!"
        
        resp = f"You are currently registered for the following events:\n\n"
        for ev_name in registered_events:
            ev_id = next((e['id'] for e in upcoming_data if e['name'] == ev_name), None)
            if ev_id:
                resp += f"- **[{ev_name}](/event/{ev_id}/)**\n"
            else:
                resp += f"- **{ev_name}**\n"
        resp += "\nYou can view and download your registration tickets in your [Tickets Panel](/tickets/)."
        return resp
        
    # Specific active event focus intent
    if focus_event_data and any(k in msg for k in ['this event', 'current event', 'details', 'about', 'when', 'where', 'venue']):
        return (
            f"You are currently viewing **[{focus_event_data['name']}](/event/{event_id}/)**:\n\n"
            f"- **Category:** {focus_event_data['category']}\n"
            f"- **Date & Time:** {focus_event_data['date']} ({focus_event_data['time']})\n"
            f"- **Venue:** {focus_event_data['venue']} ({focus_event_data['location']})\n"
            f"- **Description:** {focus_event_data['description'][:200]}...\n\n"
            f"If you are registered, you can access the [Group Chat](/events/{event_id}/chat/). If not, you can [Register Now](/event/{event_id}/register/)."
        )
        
    # Help / Platform Navigation FAQ
    if any(k in msg for k in ['help', 'faq', 'how do i', 'features', 'menu', 'options']):
        return (
            "Here are some helpful navigation links for EventOS:\n\n"
            "- **Events Directory:** [Browse all events](/event/)\n"
            "- **Create Event:** [Add a new event](/event/create/)\n"
            "- **Calendar Dashboard:** [View scheduling grid](/event/calendar/)\n"
            "- **Tickets:** [Your unique attendee entry tickets](/tickets/)\n"
            "- **QR Check-in Scanner:** [Scan tickets at the venue gate](/qr-scanner/)\n"
            "- **Group Chat:** [Message event participants](/messages/)\n\n"
            "Ask me something like **'how to register'**, **'show upcoming events'**, or **'my registrations'**!"
        )

    # Keyword search for specific event name — only trigger if message looks like an event-specific query
    event_query_keywords = ['register', 'details', 'when', 'where', 'venue', 'about', 'info', 'sign up', 'join']
    if any(k in msg for k in event_query_keywords):
        for ev in upcoming_data:
            if ev['name'].lower() in msg:
                return (
                    f"I found matching event details for **[{ev['name']}](/event/{ev['id']}/)**:\n\n"
                    f"- **Category:** {ev['category']}\n"
                    f"- **Date:** {ev['date']}\n"
                    f"- **Venue:** {ev['venue']}\n\n"
                    f"You can [view details and register here](/event/{ev['id']}/)."
                )

    return (
        f"I'm here to help with EventOS! Here are some common things you can ask me:\n\n"
        f"- **'How to register for an event'**\n"
        f"- **'Show upcoming events'**\n"
        f"- **'How to create an event'**\n"
        f"- **'My tickets & registrations'**\n"
        f"- **'Where is the QR scanner'**\n\n"
        f"Or explore the [Events Directory](/event/) directly!"
    )


# ==========================================================================
# USER & ROLE MANAGEMENT MODULE
# ==========================================================================

@admin_required
def role_management_view(request):
    """
    In-app user and role management view.
    Allows Superusers and Staff/Organizers to view user accounts, filter/search by role/keyword,
    and change roles with audit trail logging.
    """
    User = get_user_model()
    users_qs = User.objects.select_related('profile').order_by('-date_joined')

    # Search filter
    q = request.GET.get('q', '').strip()
    if q:
        users_qs = users_qs.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )

    # Role filter
    role_filter = request.GET.get('role', '').strip().lower()
    if role_filter in ['admin', 'organizer', 'volunteer', 'participant']:
        users_qs = users_qs.filter(profile__role=role_filter)

    # Calculate role metrics
    total_users = User.objects.count()
    admin_count = UserProfile.objects.filter(role='admin').count()
    organizer_count = UserProfile.objects.filter(role='organizer').count()
    volunteer_count = UserProfile.objects.filter(role='volunteer').count()
    participant_count = UserProfile.objects.filter(role='participant').count()

    # Recent role change logs
    recent_logs = RoleChangeLog.objects.select_related('user', 'changed_by').order_by('-created_at')[:15]

    available_roles = [
        ('participant', 'Participant'),
        ('volunteer', 'Volunteer'),
        ('organizer', 'Organizer'),
    ]
    if request.user.is_superuser:
        available_roles.insert(0, ('admin', 'Admin'))

    context = {
        'users_list': users_qs,
        'recent_logs': recent_logs,
        'search_query': q,
        'selected_role': role_filter,
        'total_users': total_users,
        'admin_count': admin_count,
        'organizer_count': organizer_count,
        'volunteer_count': volunteer_count,
        'participant_count': participant_count,
        'available_roles': available_roles,
        'is_superuser': request.user.is_superuser,
    }
    return render(request, 'roles/role_management.html', context)


@admin_required
def update_user_role(request, user_id):
    """
    Updates the UserProfile.role for a target user and logs the change in RoleChangeLog.
    Only superusers can assign 'admin' or modify an existing 'admin' or superuser account.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required.'}, status=405)

    User = get_user_model()
    target_user = get_object_or_404(User, pk=user_id)
    new_role = request.POST.get('role', '').strip().lower()
    notes = request.POST.get('notes', '').strip()

    valid_roles = ['admin', 'organizer', 'volunteer', 'participant']
    if new_role not in valid_roles:
        err = f"Invalid role selection: {new_role}."
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'error': err}, status=400)
        messages.error(request, err)
        return redirect('role_management')

    # Security check 1: Only Superusers can promote someone to Admin
    if new_role == 'admin' and not request.user.is_superuser:
        err = "Permission Denied: Only platform Superusers can promote an account to Admin."
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'error': err}, status=403)
        raise PermissionDenied(err)

    # Security check 2: Only Superusers can modify an existing Admin account
    profile, _ = UserProfile.objects.get_or_create(user=target_user)
    if profile.role == 'admin' and not request.user.is_superuser:
        err = "Permission Denied: Only platform Superusers can modify an existing Admin's role."
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'error': err}, status=403)
        raise PermissionDenied(err)

    # Security check 3: Superuser accounts cannot have their role changed by non-superusers
    if target_user.is_superuser and not request.user.is_superuser:
        err = "Permission Denied: Cannot modify a Superuser account."
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'error': err}, status=403)
        raise PermissionDenied(err)

    old_role = profile.role
    if old_role != new_role:
        profile.role = new_role
        profile.save()  # Triggers signal to sync User.is_staff automatically

        RoleChangeLog.objects.create(
            user=target_user,
            old_role=old_role,
            new_role=new_role,
            changed_by=request.user,
            notes=notes or f"Role updated from {old_role} to {new_role}"
        )

        target_user.refresh_from_db()
        msg_text = f"Backend Synced: Successfully updated {target_user.username}'s role from '{old_role.capitalize()}' to '{new_role.capitalize()}' (is_staff={target_user.is_staff}). Audit log entry recorded."
        messages.success(request, msg_text)
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'success',
                'message': msg_text,
                'user_id': target_user.id,
                'new_role': new_role,
                'is_staff': target_user.is_staff
            })
    else:
        msg_text = f"{target_user.username} is already assigned the {new_role.capitalize()} role."
        messages.info(request, msg_text)
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'unchanged', 'message': msg_text})

    return redirect('role_management')


# ==========================================================================
# CERTIFICATE MANAGEMENT VIEWS
# ==========================================================================

def verify_certificate(request, certificate_id):
    """
    Public verification portal for authenticating issued certificates.
    Accessible publicly without authentication.
    """
    certificate = Certificate.objects.filter(certificate_id=certificate_id).select_related('event', 'member', 'event__category', 'event__venue').first()
    is_valid = certificate is not None
    context = {
        'certificate': certificate,
        'is_valid': is_valid,
        'certificate_id_str': str(certificate_id),
    }
    return render(request, 'certificate/verify.html', context)


@login_required
def my_certificates(request):
    """
    Participant credential wallet displaying all earned certificates.
    """
    user_email = request.user.email
    certificates = Certificate.objects.filter(
        Q(user=request.user) | (Q(member__email=user_email) & ~Q(member__email=''))
    ).select_related('event', 'member').distinct().order_by('-issued_at')
    
    return render(request, 'certificate/my_certificates.html', {
        'certificates': certificates
    })


def download_certificate_pdf(request, certificate_id):
    """
    Direct download endpoint for certificate PDF.
    """
    certificate = get_object_or_404(Certificate, certificate_id=certificate_id)
    if not certificate.pdf_file:
        host_url = request.build_absolute_uri('/')
        generate_certificate_pdf(certificate, host_url=host_url)
        certificate.save()

    try:
        return FileResponse(certificate.pdf_file.open('rb'), content_type='application/pdf', as_attachment=True, filename=f"Certificate_{certificate.event.name[:20]}_{certificate.member.name}.pdf")
    except Exception:
        return redirect(certificate.pdf_file.url)


@login_required
def generate_event_certificates(request, event_id):
    """
    Admin/Organizer trigger to bulk-generate certificates for all attended participants of a completed event.
    """
    event = get_object_or_404(Event, pk=event_id)
    
    is_organizer = (
        request.user.is_staff or 
        request.user.is_superuser or 
        event.organizers.filter(id=request.user.id).exists() or
        getattr(request.user, 'profile', None) and request.user.profile.role in ['admin', 'organizer']
    )
    if not is_organizer:
        raise PermissionDenied("Only event coordinators and administrators can issue certificates.")

    if event.status not in [Event.EventStatus.COMPLETED, 'Completed']:
        messages.error(request, f"Certificates can only be generated after an event is marked as 'Completed'. Current status: {event.status}")
        return redirect('event_details', pk=event.id)

    if request.method == 'POST':
        form = CertificateBulkGenerateForm(request.POST)
        if form.is_valid():
            cert_type = form.cleaned_data['certificate_type']
            host_url = request.build_absolute_uri('/')
            
            try:
                from .tasks import bulk_generate_certificates_task
                bulk_generate_certificates_task.delay(event.id, cert_type, host_url)
                messages.success(request, f"Certificate generation task initiated in background for '{event.name}' ({cert_type}).")
            except Exception:
                from .tasks import bulk_generate_certificates_task
                result = bulk_generate_certificates_task(event.id, cert_type, host_url)
                messages.success(request, f"Certificates generated successfully: {result}")
            
            return redirect('event_details', pk=event.id)
    else:
        form = CertificateBulkGenerateForm()

    attended_count = Ticket.objects.filter(event=event, status__in=[Ticket.TicketStatus.USED, 'Used', 'Present']).count()
    if attended_count == 0:
        attended_count = Attendance.objects.filter(event=event, status=Attendance.AttendanceStatus.PRESENT).count()

    existing_certs = Certificate.objects.filter(event=event).count()

    return render(request, 'certificate/generate_certificates.html', {
        'event': event,
        'form': form,
        'attended_count': attended_count,
        'existing_certs': existing_certs,
    })


# ==========================================================================
# TEAM REGISTRATION & HACKATHON LEADERBOARD VIEWS
# ==========================================================================

@login_required
def create_team(request, event_id):
    """
    Allows a participant/leader to create a team for a team-based event.
    """
    event = get_object_or_404(Event, pk=event_id)
    if not event.is_team_event:
        messages.error(request, f"'{event.name}' is an individual event and does not support team registration.")
        return redirect('event_details', pk=event.id)

    existing_membership = TeamMembership.objects.filter(
        team__event=event,
        user=request.user,
        status='Joined'
    ).first()
    if existing_membership:
        messages.warning(request, f"You are already a member of team '{existing_membership.team.team_name}' for this event.")
        return redirect('team_detail', team_id=existing_membership.team.id)

    if request.method == 'POST':
        form = TeamForm(request.POST)
        if form.is_valid():
            team = form.save(commit=False)
            team.event = event
            team.team_leader = request.user
            team.save()

            member, _ = Member.objects.get_or_create(
                event=event,
                user=request.user,
                defaults={
                    'name': request.user.get_full_name() or request.user.username,
                    'email': request.user.email or f"{request.user.username}@example.com",
                    'phone': getattr(getattr(request.user, 'profile', None), 'phone', '') or 'N/A',
                    'department': 'General',
                    'role': 'Participant',
                    'status': 'Active'
                }
            )

            TeamMembership.objects.create(
                team=team,
                user=request.user,
                member=member,
                status='Joined'
            )

            team.check_and_update_registration()
            if team.status == Team.TeamStatus.REGISTERED:
                ticket, _ = Ticket.objects.get_or_create(
                    member=member,
                    event=event,
                    defaults={'team': team}
                )
                if not ticket.team:
                    ticket.team = team
                    ticket.save()
                if not ticket.qr_code:
                    generate_ticket_qr(ticket)
                    generate_ticket_pdf(ticket)
                    ticket.save()

            messages.success(request, f"Team '{team.team_name}' created successfully! Share your Team Code: {team.team_code}")
            return redirect('team_detail', team_id=team.id)
    else:
        form = TeamForm()

    return render(request, 'team/team_create.html', {
        'event': event,
        'form': form
    })


@login_required
def team_detail(request, team_id):
    """
    Dashboard for a team showing members, invite code, status, and tickets.
    """
    team = get_object_or_404(Team.objects.select_related('event', 'team_leader'), pk=team_id)
    memberships = team.memberships.select_related('user', 'member').filter(status='Joined')
    is_leader = (team.team_leader == request.user)
    is_member = memberships.filter(user=request.user).exists()
    is_staff = request.user.is_staff or getattr(request.user, 'profile', None) and request.user.profile.role in ['admin', 'organizer']

    if not (is_member or is_staff):
        raise PermissionDenied("You are not authorized to view this team's private dashboard.")

    member_ids = [m.member_id for m in memberships if m.member_id]
    tickets = Ticket.objects.filter(event=team.event, member_id__in=member_ids).select_related('member')

    return render(request, 'team/team_detail.html', {
        'team': team,
        'memberships': memberships,
        'is_leader': is_leader,
        'is_staff': is_staff,
        'tickets': tickets,
        'min_size': team.event.min_team_size or 1,
        'max_size': team.event.max_team_size or 4,
    })


@login_required
def join_team(request, event_id=None):
    """
    Allows a participant to join a team via team code.
    """
    event = get_object_or_404(Event, pk=event_id) if event_id else None
    initial_code = request.GET.get('code', '')

    if request.method == 'POST':
        form = TeamJoinForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['team_code']
            team_query = Team.objects.select_related('event').filter(team_code=code)
            if event:
                team_query = team_query.filter(event=event)
            team = team_query.first()

            if not team:
                messages.error(request, f"Invalid team invite code '{code}'. Please check with your team leader.")
                return render(request, 'team/team_join.html', {'form': form, 'event': event})

            if team.event.status != Event.EventStatus.ACTIVE and team.event.status != 'Active':
                messages.error(request, f"Registration for event '{team.event.name}' is closed.")
                return redirect('event_details', pk=team.event.id)

            max_size = team.event.max_team_size or 4
            if team.member_count >= max_size:
                messages.error(request, f"Team '{team.team_name}' has reached its maximum capacity of {max_size} members.")
                return render(request, 'team/team_join.html', {'form': form, 'event': team.event})

            existing = TeamMembership.objects.filter(team__event=team.event, user=request.user, status='Joined').first()
            if existing:
                if existing.team == team:
                    messages.info(request, f"You are already a member of '{team.team_name}'.")
                    return redirect('team_detail', team_id=team.id)
                else:
                    messages.error(request, f"You are already registered with team '{existing.team.team_name}' for this event.")
                    return redirect('team_detail', team_id=existing.team.id)

            member, _ = Member.objects.get_or_create(
                event=team.event,
                user=request.user,
                defaults={
                    'name': request.user.get_full_name() or request.user.username,
                    'email': request.user.email or f"{request.user.username}@example.com",
                    'phone': getattr(getattr(request.user, 'profile', None), 'phone', '') or 'N/A',
                    'department': 'General',
                    'role': 'Participant',
                    'status': 'Active'
                }
            )

            membership, _ = TeamMembership.objects.get_or_create(
                team=team,
                user=request.user,
                defaults={'member': member, 'status': 'Joined'}
            )
            membership.member = member
            membership.status = 'Joined'
            membership.save()

            is_registered = team.check_and_update_registration()
            if is_registered:
                for m_ship in team.memberships.filter(status='Joined').select_related('member', 'user'):
                    if m_ship.member:
                        t, _ = Ticket.objects.get_or_create(
                            member=m_ship.member,
                            event=team.event,
                            defaults={'team': team}
                        )
                        if not t.team:
                            t.team = team
                            t.save()
                        if not t.qr_code:
                            generate_ticket_qr(t)
                            generate_ticket_pdf(t)
                            t.save()

            messages.success(request, f"Welcome to team '{team.team_name}'! You have successfully joined.")
            return redirect('team_detail', team_id=team.id)
    else:
        form = TeamJoinForm(initial={'team_code': initial_code})

    return render(request, 'team/team_join.html', {
        'form': form,
        'event': event
    })


@login_required
def leave_team(request, team_id):
    """
    Allows a member to leave a team or leader to disband/reassign.
    """
    team = get_object_or_404(Team, pk=team_id)
    membership = TeamMembership.objects.filter(team=team, user=request.user).first()
    if not membership:
        messages.error(request, "You are not a member of this team.")
        return redirect('event_details', pk=team.event.id)

    event_id = team.event.id
    if team.team_leader == request.user:
        remaining = team.memberships.filter(status='Joined').exclude(user=request.user).first()
        if remaining:
            team.team_leader = remaining.user
            team.save()
            membership.delete()
            messages.info(request, f"You left team '{team.team_name}'. Leadership transferred to {remaining.user.username}.")
        else:
            team.delete()
            messages.info(request, f"Team '{team.team_name}' has been disbanded.")
            return redirect('event_details', pk=event_id)
    else:
        membership.delete()
        messages.info(request, f"You have left team '{team.team_name}'.")

    team.check_and_update_registration()
    return redirect('event_details', pk=event_id)


def event_leaderboard(request, event_id):
    """
    Public / Participant leaderboard showing rankings and project links.
    """
    event = get_object_or_404(Event, pk=event_id)
    teams = Team.objects.filter(event=event).select_related('team_leader').prefetch_related('memberships__user')

    ranked_teams = list(teams.filter(rank__isnull=False).order_by('rank'))
    unranked_teams = list(teams.filter(rank__isnull=True).order_by('team_name'))
    all_teams = ranked_teams + unranked_teams

    is_staff = request.user.is_authenticated and (
        request.user.is_staff or 
        request.user.is_superuser or 
        event.organizers.filter(id=request.user.id).exists() or
        getattr(request.user, 'profile', None) and request.user.profile.role in ['admin', 'organizer']
    )

    return render(request, 'team/leaderboard.html', {
        'event': event,
        'teams': all_teams,
        'ranked_teams': ranked_teams,
        'is_staff': is_staff,
    })


@login_required
def manage_leaderboard(request, event_id):
    """
    Organizer / Staff view to assign rankings and update project links for teams.
    """
    event = get_object_or_404(Event, pk=event_id)
    is_staff = (
        request.user.is_staff or 
        request.user.is_superuser or 
        event.organizers.filter(id=request.user.id).exists() or
        getattr(request.user, 'profile', None) and request.user.profile.role in ['admin', 'organizer']
    )
    if not is_staff:
        raise PermissionDenied("Only event coordinators and staff can manage competition leaderboards.")

    teams = Team.objects.filter(event=event).select_related('team_leader')

    if request.method == 'POST':
        for team in teams:
            rank_val = request.POST.get(f'rank_{team.id}', '').strip()
            link_val = request.POST.get(f'project_link_{team.id}', '').strip()
            team.rank = int(rank_val) if rank_val.isdigit() else None
            team.project_link = link_val
            team.save()

        messages.success(request, f"Leaderboard standings for '{event.name}' updated successfully!")
        return redirect('event_leaderboard', event_id=event.id)

    return render(request, 'team/manage_leaderboard.html', {
        'event': event,
        'teams': teams,
    })


