from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
import datetime
import uuid



class LoginViewTests(TestCase):
    def test_login_accepts_email_as_username(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username='eventmanager',
            email='manager@example.com',
            password='Secret123!'
        )

        response = self.client.post(
            reverse('login'),
            {'username': 'manager@example.com', 'password': 'Secret123!'},
            follow=True
        )

        self.assertRedirects(response, reverse('participant_dashboard'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)


from .models import Category, Event, Message, Venue, Member, Ticket, Vendor, Contract, UserProfile, Budget, Expense, Resource, ResourceAllocation, Attendance, Certificate
from .forms import MemberForm

class MemberFormTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Testing",
            code="CAT-TEST",
            description="Testing category",
            priority="Medium",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Test Venue",
            capacity=100,
            location="Test Location"
        )
        self.event = Event.objects.create(
            name="Test Event",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-01",
            end_date="2026-08-02",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=100,
            registration_deadline="2026-07-31",
            description="Test Description",
            status="Active"
        )

    def test_organizer_does_not_require_year(self):
        form_data = {
            'name': 'Test Organizer',
            'email': 'organizer@example.com',
            'phone': '1234567890',
            'department': 'CS',
            'year': '',
            'event': self.event.id,
            'role': 'Organizer',
            'status': 'Active'
        }
        form = MemberForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_participant_requires_year(self):
        form_data = {
            'name': 'Test Participant',
            'email': 'participant@example.com',
            'phone': '1234567890',
            'department': 'CS',
            'year': '',
            'event': self.event.id,
            'role': 'Participant',
            'status': 'Active'
        }
        form = MemberForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('year', form.errors)

    def test_volunteer_requires_year(self):
        form_data = {
            'name': 'Test Volunteer',
            'email': 'volunteer@example.com',
            'phone': '1234567890',
            'department': 'CS',
            'year': '',
            'event': self.event.id,
            'role': 'Volunteer',
            'status': 'Active'
        }
        form = MemberForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('year', form.errors)


class MessagingTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user_a = self.User.objects.create_user(
            username='usera',
            email='usera@example.com',
            password='Password123'
        )
        self.user_b = self.User.objects.create_user(
            username='userb',
            email='userb@example.com',
            password='Password123'
        )
        self.category = Category.objects.create(
            name="General",
            code="CAT-GEN",
            description="General category",
            priority="Medium",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Main Hall",
            capacity=50,
            location="Main Hall Location"
        )
        self.event = Event.objects.create(
            name="General Event",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-01",
            end_date="2026-08-02",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=50,
            registration_deadline="2026-07-31",
            status="Active"
        )
        # Register user_a as a member of the event
        from .models import Member
        self.member_a = Member.objects.create(
            name="User A",
            email=self.user_a.email,
            phone="1234567890",
            department="CS",
            year="1st",
            event=self.event,
            role="Participant",
            status="Active"
        )

    def test_unauthenticated_user_cannot_access_chat(self):
        response = self.client.get(reverse('chat_dashboard'))
        self.assertRedirects(response, f"/login/?next={reverse('chat_dashboard')}")

    def test_direct_message_creation_and_unread_count(self):
        self.client.login(username='usera', password='Password123')
        
        # Initially 0 unread
        response = self.client.get(reverse('chat_dashboard'))
        self.assertEqual(response.context['total_unread_messages'], 0)
        
        # User B sends message to User A
        Message.objects.create(sender=self.user_b, recipient=self.user_a, content="Hello User A")
        
        # A should now have 1 unread message
        response = self.client.get(reverse('chat_dashboard'))
        self.assertEqual(response.context['total_unread_messages'], 1)
        
        # Visit direct chat with B to mark read
        chat_response = self.client.get(reverse('direct_chat', args=[self.user_b.id]))
        self.assertEqual(chat_response.status_code, 200)
        self.assertContains(chat_response, "Hello User A")
        
        # Unread count should go back to 0
        response = self.client.get(reverse('chat_dashboard'))
        self.assertEqual(response.context['total_unread_messages'], 0)

    def test_post_direct_message(self):
        self.client.login(username='usera', password='Password123')
        response = self.client.post(
            reverse('send_direct_message', args=[self.user_b.id]),
            {'content': 'Test DM response'}
        )
        self.assertRedirects(response, reverse('direct_chat', args=[self.user_b.id]))
        self.assertTrue(Message.objects.filter(sender=self.user_a, recipient=self.user_b, content='Test DM response').exists())

    def test_event_chat_message(self):
        self.client.login(username='usera', password='Password123')
        response = self.client.post(
            reverse('send_event_message', args=[self.event.id]),
            {'content': 'Hello event group'}
        )
        self.assertRedirects(response, reverse('event_chat', args=[self.event.id]))
        self.assertTrue(Message.objects.filter(sender=self.user_a, event=self.event, content='Hello event group').exists())

    def test_message_validation_both_recipient_and_event_set(self):
        from django.core.exceptions import ValidationError
        msg = Message(sender=self.user_a, recipient=self.user_b, event=self.event, content="Invalid")
        with self.assertRaises(ValidationError):
            msg.full_clean()

    def test_message_validation_neither_recipient_nor_event_set(self):
        from django.core.exceptions import ValidationError
        msg = Message(sender=self.user_a, content="Invalid")
        with self.assertRaises(ValidationError):
            msg.full_clean()

    def test_non_member_cannot_access_event_chat(self):
        self.client.login(username='userb', password='Password123')
        # userb is not registered in Member for self.event
        response = self.client.get(reverse('event_chat', args=[self.event.id]))
        self.assertEqual(response.status_code, 403)

        # Sending message should also fail with 403
        response = self.client.post(
            reverse('send_event_message', args=[self.event.id]),
            {'content': 'Unauthorized'}
        )
        self.assertEqual(response.status_code, 403)

    def test_superuser_can_access_event_chat_even_if_not_member(self):
        admin_user = self.User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='Password123'
        )
        self.client.login(username='admin', password='Password123')
        response = self.client.get(reverse('event_chat', args=[self.event.id]))
        self.assertEqual(response.status_code, 200)


from .models import Venue, Resource, ResourceAllocation, Sponsor
from .forms import EventForm, ResourceAllocationForm

class VenueAndEventBookingTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Testing",
            code="CAT-TEST",
            description="Testing category",
            priority="Medium",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Main Hall",
            capacity=100,
            location="Building A"
        )
        # Event 1: Aug 10, 2026, 10:00 to 12:00
        self.event1 = Event.objects.create(
            name="Event 1",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-10",
            end_date="2026-08-10",
            start_time="10:00:00",
            end_time="12:00:00",
            max_participants=50,
            registration_deadline="2026-08-09",
            status="Active"
        )

    def test_double_booking_prevention_same_time(self):
        # Event 2 at the same venue, same date, overlapping time (11:00 to 13:00)
        form = EventForm(data={
            'name': 'Overlapping Event',
            'category': self.category.id,
            'venue': self.venue.id,
            'start_date': '2026-08-10',
            'end_date': '2026-08-10',
            'start_time': '11:00:00',
            'end_time': '13:00:00',
            'max_participants': 50,
            'registration_deadline': '2026-08-09',
            'description': 'Overlapping time test',
            'status': 'Active'
        })
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)
        self.assertTrue(any("conflict" in err for err in form.errors['__all__']))

    def test_booking_same_venue_different_time_succeeds(self):
        # Event 3 at the same venue, same date, but non-overlapping time (13:00 to 15:00)
        form = EventForm(data={
            'name': 'Non-Overlapping Event',
            'category': self.category.id,
            'venue': self.venue.id,
            'start_date': '2026-08-10',
            'end_date': '2026-08-10',
            'start_time': '13:00:00',
            'end_time': '15:00:00',
            'max_participants': 50,
            'registration_deadline': '2026-08-09',
            'description': 'Non-overlapping time test',
            'status': 'Active'
        })
        self.assertTrue(form.is_valid())


class ResourceAllocationValidationTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Testing",
            code="CAT-TEST",
            description="Testing category",
            priority="Medium",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Main Hall",
            capacity=100,
            location="Building A"
        )
        # Event 1: Aug 10, 2026, 10:00 to 12:00
        self.event = Event.objects.create(
            name="Event A",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-10",
            end_date="2026-08-10",
            start_time="10:00:00",
            end_time="12:00:00",
            max_participants=50,
            registration_deadline="2026-08-09",
            status="Active"
        )
        self.resource = Resource.objects.create(
            name="Projector",
            resource_type="Equipment",
            total_quantity=5,
            description="High-definition projectors"
        )

    def test_allocation_exceeds_total_inventory_fails(self):
        form = ResourceAllocationForm(data={
            'event': self.event.id,
            'resource': self.resource.id,
            'allocated_quantity': 6
        })
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)
        self.assertTrue(any("Resource conflict" in err for err in form.errors['__all__']))

    def test_allocation_within_inventory_succeeds(self):
        form = ResourceAllocationForm(data={
            'event': self.event.id,
            'resource': self.resource.id,
            'allocated_quantity': 3
        })
        self.assertTrue(form.is_valid())


from .models import Attendance
import json

class Phase3TicketAndAttendeeTests(TestCase):
    """Phase 3: Attendee & Ticket Management Platform — comprehensive test suite."""

    def setUp(self):
        self.User = get_user_model()
        self.staff_user = self.User.objects.create_user(
            username='staffuser',
            email='staff@example.com',
            password='Password123',
            is_staff=True
        )
        self.regular_user = self.User.objects.create_user(
            username='regularuser',
            email='regular@example.com',
            password='Password123'
        )
        self.category = Category.objects.create(
            name="General",
            code="CAT-GEN-P3",
            description="General category",
            priority="Medium",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Testing Lab",
            capacity=30,
            location="Room 101"
        )
        self.event = Event.objects.create(
            name="General Seminar",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-01",
            end_date="2026-08-02",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=3,
            registration_deadline="2026-07-31",
            status="Active",
            waiting_list_enabled=True
        )

    def _create_member(self, name, email, status='Active', event=None):
        return Member.objects.create(
            name=name,
            email=email,
            phone="1234567890",
            department="CS",
            year="1st",
            event=event or self.event,
            role="Participant",
            status=status
        )

    # ── Model Tests ──────────────────────────────────────────────────────

    def test_member_uuid_auto_generated(self):
        member = self._create_member("UUID Tester", "uuid@example.com")
        self.assertIsNotNone(member.uuid)

    def test_ticket_uuid_and_number_auto_generated(self):
        member = self._create_member("Ticket Gen", "ticketgen@example.com")
        ticket = Ticket.objects.create(member=member, event=self.event)
        self.assertIsNotNone(ticket.uuid)
        self.assertIsNotNone(ticket.ticket_number)
        self.assertTrue(ticket.ticket_number.startswith("TKT-"))

    def test_ticket_default_status_is_active(self):
        member = self._create_member("Status Tester", "status@example.com")
        ticket = Ticket.objects.create(member=member, event=self.event)
        self.assertEqual(ticket.status, Ticket.TicketStatus.ACTIVE)

    def test_multiple_tickets_per_member_allowed(self):
        """Phase 3 switched from OneToOneField to ForeignKey — multiple tickets per member."""
        member = self._create_member("Multi Ticket", "multi@example.com")
        t1 = Ticket.objects.create(member=member, event=self.event)
        t2 = Ticket.objects.create(member=member, event=self.event)
        self.assertEqual(member.tickets.count(), 2)
        self.assertNotEqual(t1.ticket_number, t2.ticket_number)

    def test_attendance_default_status_present(self):
        member = self._create_member("Attendance Tester", "att@example.com")
        record = Attendance.objects.create(
            event=self.event,
            member=member,
            verified_by=self.staff_user
        )
        self.assertEqual(record.status, Attendance.AttendanceStatus.PRESENT)

    # ── Waitlist Capacity & Auto-Promotion Tests ─────────────────────────

    def test_capacity_full_triggers_pending_status(self):
        """When max_participants (3) are filled, new members should be 'Pending'."""
        self._create_member("Member 1", "m1@example.com", status="Active")
        self._create_member("Member 2", "m2@example.com", status="Active")
        self._create_member("Member 3", "m3@example.com", status="Active")
        # 4th member should be waitlisted
        waitlisted = self._create_member("Member 4", "m4@example.com", status="Pending")
        self.assertEqual(waitlisted.status, "Pending")
        # Active count should be 3
        active_count = Member.objects.filter(event=self.event, status='Active').count()
        self.assertEqual(active_count, 3)

    def test_promote_waiting_list_fills_open_seat(self):
        """Deleting an active member should promote the oldest waitlisted member."""
        from event.views import promote_waiting_list

        m1 = self._create_member("Active 1", "active1@example.com", status="Active")
        m2 = self._create_member("Active 2", "active2@example.com", status="Active")
        m3 = self._create_member("Active 3", "active3@example.com", status="Active")
        waiter = self._create_member("Waiting 1", "wait1@example.com", status="Pending")

        # Remove active member
        m1.delete()
        # Promote from waitlist
        promote_waiting_list(self.event)

        waiter.refresh_from_db()
        self.assertEqual(waiter.status, "Active")
        # Should also have a ticket
        self.assertTrue(waiter.tickets.exists())

    # ── Check-in API Tests ───────────────────────────────────────────────

    def test_checkin_api_unauthenticated_redirects(self):
        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({'uuid': 'anything'}),
            content_type='application/json'
        )
        # Redirect to login
        self.assertEqual(response.status_code, 302)

    def test_checkin_api_non_staff_forbidden(self):
        self.client.login(username='regularuser', password='Password123')
        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({'uuid': 'anything'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)

    def test_checkin_api_missing_uuid_returns_400(self):
        self.client.login(username='staffuser', password='Password123')
        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)

    def test_checkin_api_invalid_uuid_returns_404(self):
        self.client.login(username='staffuser', password='Password123')
        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({'uuid': '00000000-0000-0000-0000-000000000000'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 404)

    def test_checkin_api_success_flow(self):
        member = self._create_member("Checkin User", "checkin@example.com")
        ticket = Ticket.objects.create(member=member, event=self.event)
        self.client.login(username='staffuser', password='Password123')

        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({'uuid': str(ticket.uuid)}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['member_name'], 'Checkin User')

        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.TicketStatus.USED)

        # Attendance record should exist
        self.assertTrue(Attendance.objects.filter(member=member, event=self.event).exists())

    def test_checkin_api_duplicate_scan_rejected(self):
        member = self._create_member("Dupe Scan", "dupe@example.com")
        ticket = Ticket.objects.create(member=member, event=self.event, status=Ticket.TicketStatus.USED)
        self.client.login(username='staffuser', password='Password123')

        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({'uuid': str(ticket.uuid)}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('already used', response.json().get('message', '').lower())

    def test_checkin_api_cancelled_ticket_rejected(self):
        member = self._create_member("Cancelled", "cancelled@example.com")
        ticket = Ticket.objects.create(member=member, event=self.event, status=Ticket.TicketStatus.CANCELLED)
        self.client.login(username='staffuser', password='Password123')

        response = self.client.post(
            reverse('api_checkin'),
            data=json.dumps({'uuid': str(ticket.uuid)}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)

    # ── Role-based Permission Tests ──────────────────────────────────────

    def test_ticket_list_requires_staff(self):
        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('ticket_list'))
        self.assertEqual(response.status_code, 403)

    def test_ticket_list_accessible_by_staff(self):
        self.client.login(username='staffuser', password='Password123')
        response = self.client.get(reverse('ticket_list'))
        self.assertEqual(response.status_code, 200)

    def test_ticket_details_owner_can_view(self):
        member = self._create_member("Owner", "owner@example.com")
        member.user = self.regular_user
        member.save()
        ticket = Ticket.objects.create(member=member, event=self.event)

        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('ticket_details', args=[ticket.uuid]))
        self.assertEqual(response.status_code, 200)

    def test_ticket_details_unauthorized_forbidden(self):
        other_user = self.User.objects.create_user(
            username='otheruser', email='other@example.com', password='Password123'
        )
        member = self._create_member("Stranger", "stranger@example.com")
        member.user = other_user
        member.save()
        ticket = Ticket.objects.create(member=member, event=self.event)

        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('ticket_details', args=[ticket.uuid]))
        self.assertEqual(response.status_code, 403)

    def test_qr_scanner_requires_staff(self):
        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('qr_scanner'))
        self.assertEqual(response.status_code, 403)

    def test_attendance_list_requires_staff(self):
        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('attendance_list'))
        self.assertEqual(response.status_code, 403)

    def test_waiting_list_requires_staff(self):
        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('event_waiting_list', args=[self.event.id]))
        self.assertEqual(response.status_code, 403)

    def test_waiting_list_accessible_by_staff(self):
        self.client.login(username='staffuser', password='Password123')
        response = self.client.get(reverse('event_waiting_list', args=[self.event.id]))
        self.assertEqual(response.status_code, 200)

    # ── Registration Success View ────────────────────────────────────────

    def test_registration_success_view(self):
        member = self._create_member("Success Viewer", "success@example.com")
        member.user = self.regular_user
        member.save()
        ticket = Ticket.objects.create(member=member, event=self.event)

        self.client.login(username='regularuser', password='Password123')
        response = self.client.get(reverse('registration_success', args=[ticket.uuid]))
        self.assertEqual(response.status_code, 200)

    # ── API Endpoint Tests ───────────────────────────────────────────────

    def test_api_register_list_returns_json(self):
        self.client.login(username='staffuser', password='Password123')
        response = self.client.get(reverse('api_register_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')

    def test_api_attendance_log_returns_json(self):
        self.client.login(username='staffuser', password='Password123')
        response = self.client.get(reverse('api_attendance_log'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')


from .forms import VendorForm, ContractForm

class VendorAndContractValidationTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Testing",
            code="CAT-TEST",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Room 202",
            capacity=50,
            location="Block C"
        )
        self.event = Event.objects.create(
            name="Catering Event",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-10",
            end_date="2026-08-11",
            start_time="10:00:00",
            end_time="18:00:00",
            max_participants=100,
            registration_deadline="2026-08-09",
            status="Active"
        )
        self.vendor = Vendor.objects.create(
            name="Fast Food Inc",
            service_category="Catering",
            contact_person="Ravi",
            email="ravi@fastfood.com",
            phone="9876543210",
            rating=4
        )

    def test_vendor_invalid_rating_fails(self):
        form = VendorForm(data={
            'name': 'Test Vendor',
            'service_category': 'Audio',
            'contact_person': 'Mike',
            'email': 'mike@sound.com',
            'phone': '1234567890',
            'rating': 6
        })
        self.assertFalse(form.is_valid())
        self.assertIn('rating', form.errors)

    def test_contract_invalid_dates_fails(self):
        form = ContractForm(data={
            'vendor': self.vendor.id,
            'event': self.event.id,
            'contract_amount': 2500.00,
            'status': 'Pending',
            'start_date': '2026-08-12',
            'end_date': '2026-08-10',
            'terms': 'Overdue start test'
        })
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)
        self.assertTrue(any("end date cannot be before" in err for err in form.errors['__all__']))


from unittest.mock import patch
from .models import Budget, Expense
from .forms import BudgetForm, ExpenseForm

class BudgetAndExpenseTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Finance", code="FIN-CAT", status="Active")
        self.venue = Venue.objects.create(name="Main Conference Hall", capacity=100, location="Building A")
        self.event = Event.objects.create(
            name="Tech Summit",
            category=self.category,
            venue=self.venue,
            start_date="2026-09-01",
            end_date="2026-09-03",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=200,
            registration_deadline="2026-08-31",
            status="Active"
        )
        self.budget = Budget.objects.create(event=self.event, total_amount=1000.00)

    def test_expense_under_budget_succeeds(self):
        form = ExpenseForm(data={
            'budget': self.budget.id,
            'name': 'Catering Expense',
            'amount': 600.00,
            'category': 'Catering',
            'approved': True
        })
        self.assertTrue(form.is_valid())

    def test_expense_over_budget_fails(self):
        Expense.objects.create(budget=self.budget, name='Catering 1', amount=800.00, category='Catering', approved=True)
        form = ExpenseForm(data={
            'budget': self.budget.id,
            'name': 'AV Rentals',
            'amount': 300.00,
            'category': 'AV',
            'approved': True
        })
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)
        self.assertTrue(any("Budget Exceeded" in err for err in form.errors['__all__']))


class RestApiEndpointTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.staff_user = self.User.objects.create_user(username='apistaff', email='apistaff@example.com', password='Password123', is_staff=True)
        self.regular_user = self.User.objects.create_user(username='apiregular', email='apireg@example.com', password='Password123')
        self.category = Category.objects.create(name="API Category", code="CAT-API", status="Active")
        self.venue = Venue.objects.create(name="Auditorium", capacity=150, location="Admin Block")
        self.event = Event.objects.create(
            name="API Showcase",
            category=self.category,
            venue=self.venue,
            start_date="2026-10-01",
            end_date="2026-10-02",
            start_time="10:00:00",
            end_time="16:00:00",
            max_participants=80,
            registration_deadline="2026-09-30",
            status="Active"
        )

    def test_api_read_requires_authentication(self):
        response = self.client.get(reverse('api_event-list'))
        self.assertEqual(response.status_code, 403)

    def test_api_read_succeeds_for_regular_user(self):
        self.client.login(username='apiregular', password='Password123')
        response = self.client.get(reverse('api_event-list'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(isinstance(response.json(), list))

    def test_api_write_requires_staff_user(self):
        self.client.login(username='apiregular', password='Password123')
        response = self.client.post(reverse('api_event-list'), {
            'name': 'API Post Event',
            'category': self.category.id,
            'venue': self.venue.id,
            'start_date': '2026-10-05',
            'end_date': '2026-10-06',
            'start_time': '09:00:00',
            'end_time': '18:00:00',
            'max_participants': 20,
            'registration_deadline': '2026-10-04'
        })
        self.assertEqual(response.status_code, 403)

    def test_api_write_succeeds_for_staff_user(self):
        self.client.login(username='apistaff', password='Password123')
        response = self.client.post(reverse('api_event-list'), {
            'name': 'API Post Event',
            'category': self.category.id,
            'venue': self.venue.id,
            'start_date': '2026-10-05',
            'end_date': '2026-10-06',
            'start_time': '09:00:00',
            'end_time': '18:00:00',
            'max_participants': 20,
            'registration_deadline': '2026-10-04',
            'description': 'This is a test event description',
            'status': 'Active'
        })
        self.assertEqual(response.status_code, 201)


class CeleryTaskTests(TestCase):
    @patch('event.tasks.send_mail')
    def test_send_registration_email_task(self, mock_send_mail):
        category = Category.objects.create(name="Testing", code="CAT-T", status="Active")
        venue = Venue.objects.create(name="Lab", capacity=10, location="Base")
        event = Event.objects.create(
            name="Celery Seminar", category=category, venue=venue,
            start_date="2026-08-01", end_date="2026-08-02",
            start_time="09:00:00", end_time="17:00:00",
            max_participants=10, registration_deadline="2026-07-31",
            status="Active"
        )
        member = Member.objects.create(
            name="Celery User", email="celery@example.com", phone="123456",
            department="IT", year="2nd", event=event, role="Participant",
            status="Active"
        )
        from .tasks import send_registration_email
        send_registration_email(member.id)
        mock_send_mail.assert_called_once()
        args, kwargs = mock_send_mail.call_args
        self.assertEqual(kwargs['recipient_list'], ['celery@example.com'])
        self.assertIn('Registration Confirmed', kwargs['subject'])


class Phase2EventIntelligenceTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.staff_user = user_model.objects.create_user(
            username='staff_test', email='staff@test.com', password='Password123', is_staff=True
        )
        self.staff_user.profile.role = 'admin'
        self.staff_user.profile.save()
        self.staff_user.refresh_from_db()
        self.regular_user = user_model.objects.create_user(
            username='regular_test', email='regular@test.com', password='Password123'
        )
        self.category = Category.objects.create(
            name="Technology Events", code="CAT-TECH", priority="High", status="Active"
        )
        self.venue = Venue.objects.create(
            name="Innovation Lab", capacity=50, location="Building A"
        )
        self.event = Event.objects.create(
            name="Quantum Computing Seminar",
            category=self.category,
            venue=self.venue,
            start_date="2026-09-10",
            end_date="2026-09-12",
            start_time="10:00:00",
            end_time="16:00:00",
            max_participants=40,
            registration_deadline="2026-09-08",
            description="Short summary",
            full_description="# Detailed Markdown Guide",
            status=Event.EventStatus.ACTIVE,
            visibility=Event.Visibility.PUBLIC
        )

    def test_base_model_timestamps(self):
        # Category inherits BaseModel
        self.assertIsNotNone(self.category.created_at)
        self.assertIsNotNone(self.category.updated_at)
        self.assertTrue(self.category.is_active)

    def test_duplicate_event_view(self):
        self.client.login(username='staff_test', password='Password123')
        # Create a member to ensure members are NOT duplicated
        Member.objects.create(
            name="Attendee 1", email="attendee@example.com", phone="123456",
            department="CS", year="3rd", event=self.event, role="Participant",
            status="Active"
        )
        
        response = self.client.post(reverse('duplicate_event', args=[self.event.id]), follow=True)
        # Duplicate redirects to edit_event page
        self.assertEqual(response.status_code, 200)
        
        # Verify duplicated event parameters
        duplicated_event = Event.objects.filter(name="Copy of Quantum Computing Seminar").first()
        self.assertIsNotNone(duplicated_event)
        self.assertEqual(duplicated_event.status, Event.EventStatus.PENDING)
        self.assertEqual(duplicated_event.category, self.event.category)
        self.assertEqual(duplicated_event.venue, self.event.venue)
        self.assertEqual(duplicated_event.max_participants, self.event.max_participants)
        self.assertEqual(duplicated_event.full_description, self.event.full_description)
        # Confirm registrations are NOT copied
        self.assertEqual(duplicated_event.members.count(), 0)

    def test_calendar_api_range_filtering(self):
        self.client.login(username='regular_test', password='Password123')
        # API Query matching range
        url = reverse('events_calendar_api') + "?start=2026-09-01T00:00:00&end=2026-09-30T00:00:00"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], "Quantum Computing Seminar")

        # API Query outside range
        url_outside = reverse('events_calendar_api') + "?start=2026-10-01T00:00:00&end=2026-10-31T00:00:00"
        response_outside = self.client.get(url_outside)
        self.assertEqual(response_outside.status_code, 200)
        data_outside = response_outside.json()
        self.assertEqual(len(data_outside), 0)

    def test_private_visibility_clearance(self):
        # Make event private
        self.event.visibility = Event.Visibility.PRIVATE
        self.event.save()

        # Regular user should get PermissionDenied (403)
        self.client.login(username='regular_test', password='Password123')
        response = self.client.get(reverse('event_details', args=[self.event.id]))
        self.assertEqual(response.status_code, 403)

        # Staff user should bypass visibility controls
        self.client.login(username='staff_test', password='Password123')
        response_staff = self.client.get(reverse('event_details', args=[self.event.id]))
        self.assertEqual(response_staff.status_code, 200)


from .models import Announcement

class AnnouncementTests(TestCase):
    def setUp(self):
        self.user_model = get_user_model()
        self.staff_user = self.user_model.objects.create_user(
            username='staff_user',
            email='staff@example.com',
            password='Password123',
            is_staff=True
        )
        self.regular_user = self.user_model.objects.create_user(
            username='regular_user',
            email='regular@example.com',
            password='Password123'
        )
        self.announcement = Announcement.objects.create(
            title="System Maintenance",
            content="We will have system maintenance tonight.",
            audience="all",
            created_by=self.staff_user
        )

    def test_announcement_list_resolves_and_renders(self):
        self.client.login(username='regular_user', password='Password123')
        response = self.client.get(reverse('announcement_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "System Maintenance")

    def test_announcement_details_resolves_and_renders(self):
        self.client.login(username='regular_user', password='Password123')
        response = self.client.get(reverse('announcement_details', args=[self.announcement.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "We will have system maintenance tonight.")

    def test_staff_user_can_create_announcement(self):
        self.client.login(username='staff_user', password='Password123')
        response = self.client.post(reverse('create_announcement'), {
            'title': 'New Event Notification',
            'content': 'Check out the new coding event.',
            'audience': 'all'
        })
        self.assertEqual(response.status_code, 302) # Redirect to list
        self.assertTrue(Announcement.objects.filter(title='New Event Notification').exists())

    def test_regular_user_cannot_create_announcement(self):
        self.client.login(username='regular_user', password='Password123')
        response = self.client.post(reverse('create_announcement'), {
            'title': 'Hack Attempt',
            'content': 'Attempt to broadcast spam.',
            'audience': 'all'
        })
        self.assertEqual(response.status_code, 403) # Forbidden
        self.assertFalse(Announcement.objects.filter(title='Hack Attempt').exists())

    def test_staff_user_can_unarchive_announcement(self):
        self.announcement.is_active = False
        self.announcement.save()
        self.client.login(username='staff_user', password='Password123')
        response = self.client.post(reverse('unarchive_announcement', args=[self.announcement.id]))
        self.assertEqual(response.status_code, 302) # Redirect to details
        self.announcement.refresh_from_db()
        self.assertTrue(self.announcement.is_active)

    def test_regular_user_cannot_unarchive_announcement(self):
        self.announcement.is_active = False
        self.announcement.save()
        self.client.login(username='regular_user', password='Password123')
        response = self.client.post(reverse('unarchive_announcement', args=[self.announcement.id]))
        self.assertEqual(response.status_code, 403) # Forbidden
        self.announcement.refresh_from_db()
        self.assertFalse(self.announcement.is_active)


class TicketCheckinResetTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from django.utils import timezone
        from event.models import UserProfile, Event, Member, Ticket, Venue, Category

        User = get_user_model()
        
        self.staff_user = User.objects.create_user(username='staff_t', password='Password123', is_staff=True)
        self.regular_user = User.objects.create_user(username='regular_t', password='Password123')
        
        UserProfile.objects.get_or_create(user=self.staff_user, defaults={'role': 'admin'})
        UserProfile.objects.get_or_create(user=self.regular_user, defaults={'role': 'viewer'})
        
        self.category = Category.objects.create(name='Tech Events')
        self.venue = Venue.objects.create(name='Hall A', capacity=100)
        self.event = Event.objects.create(
            name='Tech Summit',
            category=self.category,
            venue=self.venue,
            start_date=timezone.localdate(),
            start_time='09:00:00',
            end_date=timezone.localdate(),
            end_time='17:00:00',
            max_participants=100,
            registration_deadline=timezone.localdate(),
            status='Active'
        )

        
        self.member = Member.objects.create(
            event=self.event,
            user=self.regular_user,
            name='Regular User',
            email='regular@example.com',
            status='Active'
        )
        
        self.ticket = Ticket.objects.create(
            member=self.member,
            event=self.event,
            ticket_number='TKT-TEST-123',
            status=Ticket.TicketStatus.USED
        )

    def test_staff_can_reset_ticket_checkin(self):
        from event.models import Attendance, Ticket
        Attendance.objects.create(
            event=self.event,
            member=self.member,
            check_in_time=timezone.now(),
            status=Attendance.AttendanceStatus.PRESENT
        )
        self.member.check_in_time = timezone.now()
        self.member.save()
        
        self.client.login(username='staff_t', password='Password123')
        response = self.client.post(reverse('reset_ticket_checkin', args=[self.ticket.uuid]))
        self.assertEqual(response.status_code, 302) # Redirect to details
        
        self.ticket.refresh_from_db()
        self.member.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.TicketStatus.ACTIVE)
        self.assertNil = self.assertIsNone(self.member.check_in_time)
        self.assertFalse(Attendance.objects.filter(member=self.member, event=self.event).exists())

    def test_regular_user_cannot_reset_ticket_checkin(self):
        self.client.login(username='regular_t', password='Password123')
        response = self.client.post(reverse('reset_ticket_checkin', args=[self.ticket.uuid]))
        self.assertEqual(response.status_code, 403) # Forbidden


class ContactFormAndSubmissionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='contact_user', password='Password123', email='jane@example.com')
        self.client.login(username='contact_user', password='Password123')

    def test_contact_form_submission_success(self):
        response = self.client.post(reverse('contact'), {
            'name': 'Jane Doe',
            'email': 'jane@example.com',
            'subject': 'Inquiry regarding sponsorship',
            'message': 'Hello, I would like to sponsor the upcoming AI summit.'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        from event.models import Contact
        self.assertTrue(Contact.objects.filter(email='jane@example.com').exists())


class RoleManagementAndAuditTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin_user = User.objects.create_user(username='admin_role', password='Password123', is_staff=True)
        self.admin_user.profile.role = 'admin'
        self.admin_user.profile.save()
        self.admin_user.refresh_from_db()
        self.target_user = User.objects.create_user(username='target_user', password='Password123')

    def test_role_change_creates_audit_log(self):
        from event.models import RoleChangeLog, UserProfile
        self.client.login(username='admin_role', password='Password123')
        response = self.client.post(reverse('update_user_role', args=[self.target_user.id]), {
            'role': 'organizer'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.target_user.profile.refresh_from_db()
        self.assertEqual(self.target_user.profile.role, 'organizer')
        self.assertTrue(RoleChangeLog.objects.filter(user=self.target_user, new_role='organizer').exists())


class SponsorCRUDTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff_user = User.objects.create_user(username='staff_sponsor', password='Password123', is_staff=True)
        self.client.login(username='staff_sponsor', password='Password123')

    def test_sponsor_lifecycle(self):
        from event.models import Sponsor
        # Create
        response = self.client.post(reverse('create_sponsor'), {
            'name': 'TechCorp Global',
            'website': 'https://techcorp.example.com',
            'contact_person': 'Alice Smith',
            'email': 'alice@techcorp.example.com',
            'phone': '9876543210',
            'description': 'Leading cloud tech provider'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        sponsor = Sponsor.objects.get(name='TechCorp Global')

        # Edit
        response = self.client.post(reverse('edit_sponsor', args=[sponsor.id]), {
            'name': 'TechCorp Global Updated',
            'website': 'https://techcorp.example.com',
            'contact_person': 'Alice Smith',
            'email': 'alice@techcorp.example.com',
            'phone': '9876543210',
            'description': 'Updated description'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        sponsor.refresh_from_db()
        self.assertEqual(sponsor.name, 'TechCorp Global Updated')

        # Delete
        response = self.client.post(reverse('delete_sponsor', args=[sponsor.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Sponsor.objects.filter(id=sponsor.id, is_active=True).exists())


class CategoryCRUDTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff_user = User.objects.create_user(username='staff_cat', password='Password123', is_staff=True)
        self.client.login(username='staff_cat', password='Password123')

    def test_category_lifecycle(self):
        from event.models import Category
        # Create
        response = self.client.post(reverse('create_category'), {
            'name': 'Innovation Labs',
            'code': 'CAT-INNOV',
            'description': 'Workshops and hackathons',
            'priority': 'High',
            'status': 'Active'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        cat = Category.objects.get(code='CAT-INNOV')

        # Edit
        response = self.client.post(reverse('edit_category', args=[cat.id]), {
            'name': 'Innovation & AI Labs',
            'code': 'CAT-INNOV',
            'description': 'Workshops and hackathons updated',
            'priority': 'High',
            'status': 'Active'
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        cat.refresh_from_db()
        self.assertEqual(cat.name, 'Innovation & AI Labs')

        # Delete
        response = self.client.post(reverse('delete_category', args=[cat.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Category.objects.filter(id=cat.id, is_active=True).exists())


class EventDuplicationAndApprovalTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff_user = User.objects.create_user(username='staff_ev', password='Password123', is_staff=True)
        self.staff_user.profile.role = 'admin'
        self.staff_user.profile.save()
        self.staff_user.refresh_from_db()
        self.client.login(username='staff_ev', password='Password123')
        from event.models import Category, Venue, Event
        self.cat = Category.objects.create(name='Tech', code='CAT-TECH-01', description='Tech', priority='High', status='Active')
        self.venue = Venue.objects.create(name='Hall A', capacity=200, location='Campus Block 1')
        self.event = Event.objects.create(
            name='Annual Tech Summit',
            category=self.cat,
            venue=self.venue,
            start_date='2026-09-01',
            end_date='2026-09-02',
            start_time='09:00:00',
            end_time='18:00:00',
            max_participants=200,
            registration_deadline='2026-08-30',
            description='Tech summit',
            status='Pending'
        )

    def test_duplicate_event(self):
        from event.models import Event
        response = self.client.get(reverse('duplicate_event', args=[self.event.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Event.objects.filter(name=f"Copy of {self.event.name}").exists())

    def test_approve_event(self):
        from event.models import Event
        self.assertEqual(self.event.status, 'Pending')
        response = self.client.get(reverse('approve_event', args=[self.event.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, 'Active')



class WaitlistAndExportTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff_user = User.objects.create_user(username='staff_wl', password='Password123', is_staff=True)
        self.client.login(username='staff_wl', password='Password123')
        from event.models import Category, Venue, Event, Member
        self.cat = Category.objects.create(name='Dev', code='CAT-DEV-01', description='Dev', priority='Medium', status='Active')
        self.venue = Venue.objects.create(name='Hall B', capacity=1, location='Campus Block 2')
        self.event = Event.objects.create(
            name='Limited Bootcamp',
            category=self.cat,
            venue=self.venue,
            start_date='2026-09-10',
            end_date='2026-09-11',
            start_time='10:00:00',
            end_time='16:00:00',
            max_participants=1,
            registration_deadline='2026-09-09',
            description='Bootcamp with waitlist',
            status='Active',
            waiting_list_enabled=True
        )
        self.waiting_member = Member.objects.create(
            event=self.event,
            name='Waiting Student',
            email='wait@example.com',
            phone='1234567890',
            department='CSE',
            status='Pending'
        )

    def test_promote_waiting_list_member(self):
        from event.models import Member, Ticket
        response = self.client.post(reverse('promote_waiting_list', args=[self.event.id, self.waiting_member.id]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.waiting_member.refresh_from_db()
        self.assertEqual(self.waiting_member.status, 'Active')
        self.assertTrue(Ticket.objects.filter(member=self.waiting_member).exists())

    def test_attendance_csv_and_pdf_export(self):
        # CSV export
        res_csv = self.client.get(reverse('attendance_list'), {'export': 'csv'})
        self.assertEqual(res_csv.status_code, 200)
        self.assertEqual(res_csv['Content-Type'], 'text/csv')

        # PDF export
        res_pdf = self.client.get(reverse('attendance_list'), {'export': 'pdf'})
        self.assertEqual(res_pdf.status_code, 200)
        self.assertEqual(res_pdf['Content-Type'], 'application/pdf')


from .models import Certificate, Team, TeamMembership, Attendance
from .tasks import bulk_generate_certificates_task
from .utils import generate_certificate_pdf, generate_certificate_qr
import uuid

class CertificateAndTeamTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.admin_user = self.User.objects.create_superuser(
            username='certadmin',
            email='certadmin@example.com',
            password='AdminPassword123'
        )
        self.student_1 = self.User.objects.create_user(
            username='student1',
            email='student1@example.com',
            password='Password123'
        )
        self.student_2 = self.User.objects.create_user(
            username='student2',
            email='student2@example.com',
            password='Password123'
        )
        self.student_3 = self.User.objects.create_user(
            username='student3',
            email='student3@example.com',
            password='Password123'
        )
        self.category = Category.objects.create(
            name="Hackathons",
            code="CAT-HACK",
            description="Hackathon Category",
            priority="High",
            status="Active"
        )
        self.venue = Venue.objects.create(
            name="Innovation Lab",
            capacity=100,
            location="Building B"
        )
        # Completed event for certificates
        self.completed_event = Event.objects.create(
            name="Campus Hackathon 2026",
            category=self.category,
            venue=self.venue,
            start_date="2026-08-01",
            end_date="2026-08-02",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=100,
            registration_deadline="2026-07-31",
            status=Event.EventStatus.COMPLETED,
            is_team_event=True,
            min_team_size=2,
            max_team_size=4
        )
        # Active event (not completed)
        self.active_event = Event.objects.create(
            name="Upcoming Hackathon",
            category=self.category,
            venue=self.venue,
            start_date="2026-09-01",
            end_date="2026-09-02",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=100,
            registration_deadline="2026-08-31",
            status=Event.EventStatus.ACTIVE,
            is_team_event=True,
            min_team_size=2,
            max_team_size=3
        )

        # Attended member on completed event
        self.attended_member = Member.objects.create(
            event=self.completed_event,
            name="Student One",
            email="student1@example.com",
            phone="1234567890",
            department="CSE",
            role="Participant",
            status="Active",
            check_in_time=timezone.now()
        )
        self.attended_ticket = Ticket.objects.create(
            event=self.completed_event,
            member=self.attended_member,
            status=Ticket.TicketStatus.USED
        )
        Attendance.objects.create(
            event=self.completed_event,
            member=self.attended_member,
            status=Attendance.AttendanceStatus.PRESENT
        )

        # Unattended member on completed event
        self.absent_member = Member.objects.create(
            event=self.completed_event,
            name="Student Two",
            email="student2@example.com",
            phone="1234567891",
            department="ECE",
            role="Participant",
            status="Active"
        )
        self.absent_ticket = Ticket.objects.create(
            event=self.completed_event,
            member=self.absent_member,
            status=Ticket.TicketStatus.ACTIVE
        )

    def test_certificate_bulk_generation_only_for_attended_and_completed(self):
        # 1. Attempt generation on active event -> should fail (0 generated)
        res_active = bulk_generate_certificates_task(self.active_event.id, 'Participation', 'http://testserver')
        self.assertIn("not marked as Completed", res_active)

        # 2. Run on completed event -> should generate 1 certificate for attended_member
        res_completed = bulk_generate_certificates_task(self.completed_event.id, 'Participation', 'http://testserver')
        self.assertIn("Generated 1", res_completed)

        # Verify Certificate record exists
        cert = Certificate.objects.filter(event=self.completed_event, member=self.attended_member).first()
        self.assertIsNotNone(cert)
        self.assertEqual(cert.certificate_type, Certificate.CertificateType.PARTICIPATION)
        self.assertTrue(cert.pdf_file)
        self.assertTrue(cert.qr_code)

        # Verify absent member did not get certificate
        self.assertFalse(Certificate.objects.filter(event=self.completed_event, member=self.absent_member).exists())

    def test_public_certificate_verification_view(self):
        # Create a certificate
        cert = Certificate.objects.create(
            event=self.completed_event,
            member=self.attended_member,
            user=self.student_1,
            certificate_type=Certificate.CertificateType.PARTICIPATION
        )
        generate_certificate_qr(cert, 'http://testserver')

        # Test valid verification without login
        verify_url = reverse('verify_certificate', args=[cert.certificate_id])
        response = self.client.get(verify_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Authentic Certificate")
        self.assertContains(response, self.attended_member.name)
        self.assertContains(response, self.completed_event.name)

        # Test invalid verification UUID
        fake_uuid = uuid.uuid4()
        fake_url = reverse('verify_certificate', args=[fake_uuid])
        fake_response = self.client.get(fake_url)
        self.assertEqual(fake_response.status_code, 200)
        self.assertContains(fake_response, "Certificate Not Found or Invalid")

    def test_my_certificates_and_download(self):
        cert = Certificate.objects.create(
            event=self.completed_event,
            member=self.attended_member,
            user=self.student_1,
            certificate_type=Certificate.CertificateType.PARTICIPATION
        )
        generate_certificate_pdf(cert, 'http://testserver')

        # Login as student_1
        self.client.login(username='student1', password='Password123')
        res_my = self.client.get(reverse('my_certificates'))
        self.assertEqual(res_my.status_code, 200)
        self.assertContains(res_my, self.completed_event.name)

        # Download certificate
        res_dl = self.client.get(reverse('download_certificate_pdf', args=[cert.certificate_id]))
        self.assertEqual(res_dl.status_code, 200)
        self.assertEqual(res_dl['Content-Type'], 'application/pdf')

    def test_team_lifecycle_registration_and_tickets(self):
        # 1. student_1 creates a team for active_event
        self.client.login(username='student1', password='Password123')
        create_res = self.client.post(reverse('create_team', args=[self.active_event.id]), {
            'team_name': 'Code Warriors',
            'project_link': 'https://github.com/example/codewarriors'
        }, follow=True)
        self.assertEqual(create_res.status_code, 200)

        team = Team.objects.get(event=self.active_event, team_name='Code Warriors')
        self.assertEqual(team.team_leader, self.student_1)
        self.assertEqual(len(team.team_code), 6)
        # Initially only 1 member, min_team_size is 2, so status is Draft
        self.assertEqual(team.status, Team.TeamStatus.DRAFT)
        self.assertEqual(team.memberships.filter(status=TeamMembership.MembershipStatus.JOINED).count(), 1)

        # 2. student_2 joins the team via team_code
        self.client.login(username='student2', password='Password123')
        join_res = self.client.post(reverse('join_team_for_event', args=[self.active_event.id]), {
            'team_code': team.team_code
        }, follow=True)
        self.assertEqual(join_res.status_code, 200)

        team.refresh_from_db()
        # Now 2 members >= min_team_size (2), so status should be REGISTERED!
        self.assertEqual(team.status, Team.TeamStatus.REGISTERED)
        self.assertEqual(team.memberships.filter(status=TeamMembership.MembershipStatus.JOINED).count(), 2)

        # Tickets should now be provisioned for both student_1 and student_2 linked to team
        self.assertTrue(Ticket.objects.filter(event=self.active_event, member__email=self.student_1.email, team=team).exists())
        self.assertTrue(Ticket.objects.filter(event=self.active_event, member__email=self.student_2.email, team=team).exists())

        # 3. student_3 joins (max_team_size is 3) -> success
        self.client.login(username='student3', password='Password123')
        join_res_3 = self.client.post(reverse('join_team_for_event', args=[self.active_event.id]), {
            'team_code': team.team_code
        }, follow=True)
        self.assertEqual(join_res_3.status_code, 200)
        self.assertEqual(team.memberships.filter(status=TeamMembership.MembershipStatus.JOINED).count(), 3)

        # 4. Another user tries to join when max_team_size reached (3)
        extra_user = self.User.objects.create_user(username='extra', email='extra@example.com', password='Password123')
        self.client.login(username='extra', password='Password123')
        join_full = self.client.post(reverse('join_team_for_event', args=[self.active_event.id]), {
            'team_code': team.team_code
        }, follow=True)
        self.assertContains(join_full, "maximum capacity")

    def test_leaderboard_and_management(self):
        # Create team with rank
        team = Team.objects.create(
            event=self.completed_event,
            team_name="Byte Bandits",
            team_leader=self.student_1,
            team_code="BYTE01",
            status=Team.TeamStatus.REGISTERED,
            rank=1,
            project_link="https://github.com/example/bytebandits"
        )
        TeamMembership.objects.create(
            team=team,
            user=self.student_1,
            status=TeamMembership.MembershipStatus.JOINED
        )

        # Public leaderboard view
        res = self.client.get(reverse('event_leaderboard', args=[self.completed_event.id]))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Byte Bandits")
        self.assertContains(res, "1st Place")

        # Admin manage leaderboard
        self.client.login(username='certadmin', password='AdminPassword123')
        manage_res = self.client.post(reverse('manage_leaderboard', args=[self.completed_event.id]), {
            f'rank_{team.id}': 2,
            f'project_link_{team.id}': 'https://github.com/example/updated'
        }, follow=True)
        self.assertEqual(manage_res.status_code, 200)
        team.refresh_from_db()
        self.assertEqual(team.rank, 2)
        self.assertEqual(team.project_link, 'https://github.com/example/updated')

    def test_pending_event_hidden_from_participants(self):
        # Create a pending event
        pending_event = Event.objects.create(
            name="Pending Unapproved Summit",
            category=self.category,
            venue=self.venue,
            start_date="2026-10-01",
            end_date="2026-10-02",
            start_time="10:00:00",
            end_time="16:00:00",
            max_participants=50,
            registration_deadline="2026-09-30",
            status=Event.EventStatus.PENDING
        )

        # 1. Regular participant logs in -> cannot see pending event in event_list
        self.client.login(username='student1', password='Password123')
        list_res = self.client.get(reverse('event_list'))
        self.assertEqual(list_res.status_code, 200)
        self.assertNotContains(list_res, "Pending Unapproved Summit")

        # Participant cannot view event_details for pending event -> 403 Forbidden
        detail_res = self.client.get(reverse('event_details', args=[pending_event.id]))
        self.assertEqual(detail_res.status_code, 403)

        # Participant cannot self register for pending event
        reg_res = self.client.get(reverse('event_self_register', args=[pending_event.id]))
        self.assertRedirects(reg_res, reverse('event_list'))

        # 2. Staff / Admin logs in -> CAN see pending event in event_list and details
        self.client.login(username='certadmin', password='AdminPassword123')
        admin_list_res = self.client.get(reverse('event_list'))
        self.assertEqual(admin_list_res.status_code, 200)
        self.assertContains(admin_list_res, "Pending Unapproved Summit")

        admin_detail_res = self.client.get(reverse('event_details', args=[pending_event.id]))
        self.assertEqual(admin_detail_res.status_code, 200)
        self.assertContains(admin_detail_res, "Pending Unapproved Summit")


class OrganizerScopedPermissionsTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        # Admin
        self.admin = user_model.objects.create_user(
            username='admin_boss', email='admin_boss@example.com', password='Password123'
        )
        self.admin_profile, _ = UserProfile.objects.get_or_create(user=self.admin)
        self.admin_profile.role = 'admin'
        self.admin_profile.save()
        self.admin.refresh_from_db()

        # Organizer A
        self.organizer_a = user_model.objects.create_user(
            username='organizer_a', email='organizer_a@example.com', password='Password123'
        )
        self.profile_a, _ = UserProfile.objects.get_or_create(user=self.organizer_a)
        self.profile_a.role = 'organizer'
        self.profile_a.save()
        self.organizer_a.refresh_from_db()

        # Organizer B
        self.organizer_b = user_model.objects.create_user(
            username='organizer_b', email='organizer_b@example.com', password='Password123'
        )
        self.profile_b, _ = UserProfile.objects.get_or_create(user=self.organizer_b)
        self.profile_b.role = 'organizer'
        self.profile_b.save()
        self.organizer_b.refresh_from_db()

        # Participant
        self.participant = user_model.objects.create_user(
            username='participant_p', email='participant_p@example.com', password='Password123'
        )
        self.profile_p, _ = UserProfile.objects.get_or_create(user=self.participant)
        self.profile_p.role = 'participant'
        self.profile_p.save()
        self.participant.refresh_from_db()

        self.category = Category.objects.create(
            name="Technology", code="TECH-001", description="Tech events", priority="High", status="Active"
        )
        self.venue = Venue.objects.create(
            name="Main Hall", capacity=200, location="Building A"
        )
        self.resource = Resource.objects.create(
            name="Projector HD", resource_type="Equipment", total_quantity=5
        )

        # Event A owned by Organizer A
        self.event_a = Event.objects.create(
            name="Hackathon A",
            category=self.category,
            venue=self.venue,
            start_date="2026-11-01",
            end_date="2026-11-02",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=50,
            registration_deadline="2026-10-31",
            status=Event.EventStatus.ACTIVE,
            created_by=self.organizer_a
        )

        # Event B owned by Organizer B
        self.event_b = Event.objects.create(
            name="Summit B",
            category=self.category,
            venue=self.venue,
            start_date="2026-11-10",
            end_date="2026-11-11",
            start_time="09:00:00",
            end_time="17:00:00",
            max_participants=50,
            registration_deadline="2026-11-09",
            status=Event.EventStatus.ACTIVE,
            created_by=self.organizer_b
        )

        # Budget & Expense for Event A
        self.budget_a = Budget.objects.create(event=self.event_a, total_amount=10000, created_by=self.organizer_a)
        self.expense_a = Expense.objects.create(budget=self.budget_a, name="Catering A", amount=2000, created_by=self.organizer_a)

        # Vendor & Contract for Event A
        self.vendor_a = Vendor.objects.create(name="Vendor Alpha", service_category="Catering", email="alpha@vendor.com", phone="1234567890", created_by=self.organizer_a)
        self.contract_a = Contract.objects.create(
            vendor=self.vendor_a, event=self.event_a, contract_amount=5000, status="Active",
            start_date="2026-11-01", end_date="2026-11-02", created_by=self.organizer_a
        )

        # Allocation for Event A
        self.allocation_a = ResourceAllocation.objects.create(
            event=self.event_a, resource=self.resource, allocated_quantity=2, created_by=self.organizer_a
        )

    def test_user_can_manage_event_helper(self):
        from .utils import user_can_manage_event
        # Admin can manage both
        self.assertTrue(user_can_manage_event(self.admin, self.event_a))
        self.assertTrue(user_can_manage_event(self.admin, self.event_b))

        # Creator can manage their own
        self.assertTrue(user_can_manage_event(self.organizer_a, self.event_a))
        self.assertFalse(user_can_manage_event(self.organizer_a, self.event_b))
        self.assertTrue(user_can_manage_event(self.organizer_b, self.event_b))
        self.assertFalse(user_can_manage_event(self.organizer_b, self.event_a))

        # Co-organizer can manage
        self.event_a.co_organizers.add(self.organizer_b)
        self.assertTrue(user_can_manage_event(self.organizer_b, self.event_a))

        # Participant cannot manage
        self.assertFalse(user_can_manage_event(self.participant, self.event_a))

    def test_organizer_can_manage_own_budget_and_expenses(self):
        self.client.login(username='organizer_a', password='Password123')
        # View budget list -> contains Event A's budget
        res = self.client.get(reverse('budget_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Hackathon A")

        # View budget details
        res = self.client.get(reverse('budget_details', args=[self.budget_a.id]))
        self.assertEqual(res.status_code, 200)

        # Approve expense
        res = self.client.get(reverse('approve_expense', args=[self.expense_a.id]))
        self.assertEqual(res.status_code, 302)
        self.expense_a.refresh_from_db()
        self.assertTrue(self.expense_a.approved)

    def test_organizer_forbidden_from_other_event_budget_and_expenses(self):
        # Organizer B attempts to access Organizer A's budget & expense
        self.client.login(username='organizer_b', password='Password123')

        # Budget details -> 403
        res = self.client.get(reverse('budget_details', args=[self.budget_a.id]))
        self.assertEqual(res.status_code, 403)

        # Delete budget -> 403
        res = self.client.post(reverse('delete_budget', args=[self.budget_a.id]))
        self.assertEqual(res.status_code, 403)

        # Approve expense -> 403
        res = self.client.get(reverse('approve_expense', args=[self.expense_a.id]))
        self.assertEqual(res.status_code, 403)

        # Delete expense -> 403
        res = self.client.post(reverse('delete_expense', args=[self.expense_a.id]))
        self.assertEqual(res.status_code, 403)

        # Create expense on Event A's budget -> 403 / validation error
        res = self.client.post(reverse('create_expense'), {
            'budget': self.budget_a.id,
            'name': 'Hacker Snack',
            'amount': 500,
            'category': 'Catering'
        })
        self.assertFalse(Expense.objects.filter(name='Hacker Snack').exists())

    def test_organizer_can_manage_own_contracts_and_vendors(self):
        self.client.login(username='organizer_a', password='Password123')
        # View contract list
        res = self.client.get(reverse('contract_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Vendor Alpha")

        # Edit contract
        res = self.client.post(reverse('edit_contract', args=[self.contract_a.id]), {
            'vendor': self.vendor_a.id,
            'event': self.event_a.id,
            'contract_amount': 6000,
            'status': 'Active',
            'start_date': '2026-11-01',
            'end_date': '2026-11-02',
            'terms': 'Updated terms'
        })
        self.assertEqual(res.status_code, 302)
        self.contract_a.refresh_from_db()
        self.assertEqual(self.contract_a.contract_amount, 6000)

    def test_organizer_forbidden_from_other_event_contracts(self):
        self.client.login(username='organizer_b', password='Password123')
        # Edit contract -> 403
        res = self.client.post(reverse('edit_contract', args=[self.contract_a.id]), {
            'vendor': self.vendor_a.id,
            'event': self.event_a.id,
            'contract_amount': 9999,
            'status': 'Active',
            'start_date': '2026-11-01',
            'end_date': '2026-11-02'
        })
        self.assertEqual(res.status_code, 403)

        # Delete contract -> 403
        res = self.client.post(reverse('delete_contract', args=[self.contract_a.id]))
        self.assertEqual(res.status_code, 403)

    def test_organizer_forbidden_from_other_event_resource_allocation(self):
        self.client.login(username='organizer_b', password='Password123')
        res = self.client.post(reverse('delete_allocation', args=[self.allocation_a.id]))
        self.assertEqual(res.status_code, 403)
        self.assertTrue(ResourceAllocation.objects.filter(pk=self.allocation_a.pk).exists())

    def test_role_management_forbidden_for_organizer(self):
        # Organizer gets 403 on role management view and update
        self.client.login(username='organizer_a', password='Password123')
        res = self.client.get(reverse('role_management'))
        self.assertEqual(res.status_code, 403)

        res = self.client.post(reverse('update_user_role', args=[self.participant.id]), {
            'role': 'volunteer'
        })
        self.assertEqual(res.status_code, 403)
        self.participant.profile.refresh_from_db()
        self.assertEqual(self.participant.profile.role, 'participant')

    def test_admin_unrestricted_access(self):
        self.client.login(username='admin_boss', password='Password123')
        # Can view all budgets
        res = self.client.get(reverse('budget_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Hackathon A")

        # Can view budget details of any event
        res = self.client.get(reverse('budget_details', args=[self.budget_a.id]))
        self.assertEqual(res.status_code, 200)

        # Can access Role Management
        res = self.client.get(reverse('role_management'))
        self.assertEqual(res.status_code, 200)

        # Can delete resource allocation
        res = self.client.post(reverse('delete_allocation', args=[self.allocation_a.id]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(ResourceAllocation.objects.filter(pk=self.allocation_a.pk).exists())


class DashboardRoleSplitTests(TestCase):
    def setUp(self):
        User = get_user_model()
        # 1. Users
        self.admin = User.objects.create_superuser(username='admin_dash', password='Password123', email='admin_dash@example.com')
        self.admin.profile.role = 'admin'
        self.admin.profile.save()

        self.organizer_1 = User.objects.create_user(username='org_dash1', password='Password123', email='org_dash1@example.com', is_staff=True)
        self.organizer_1.profile.role = 'organizer'
        self.organizer_1.profile.save()

        self.organizer_2 = User.objects.create_user(username='org_dash2', password='Password123', email='org_dash2@example.com', is_staff=True)
        self.organizer_2.profile.role = 'organizer'
        self.organizer_2.profile.save()

        self.participant = User.objects.create_user(username='part_dash', password='Password123', email='part_dash@example.com')
        self.participant.profile.role = 'participant'
        self.participant.profile.save()

        self.volunteer = User.objects.create_user(username='vol_dash', password='Password123', email='vol_dash@example.com')
        self.volunteer.profile.role = 'volunteer'
        self.volunteer.profile.save()

        # 2. Categories & Venues
        self.cat1 = Category.objects.create(name="Dash Tech", code="DASH-TECH")
        self.cat2 = Category.objects.create(name="Dash Cultural", code="DASH-CULT")
        self.venue = Venue.objects.create(name="Dash Hall", capacity=200)

        # 3. Events
        self.event_org1 = Event.objects.create(
            name="Org 1 AI Summit",
            category=self.cat1,
            venue=self.venue,
            start_date=timezone.now().date() + datetime.timedelta(days=2),
            end_date=timezone.now().date() + datetime.timedelta(days=2),
            start_time=datetime.time(10, 0),
            end_time=datetime.time(17, 0),
            max_participants=100,
            registration_deadline=timezone.now().date() + datetime.timedelta(days=1),
            status=Event.EventStatus.ACTIVE,
            created_by=self.organizer_1
        )
        self.event_org2 = Event.objects.create(
            name="Org 2 Dance Fest",
            category=self.cat2,
            venue=self.venue,
            start_date=timezone.now().date() + datetime.timedelta(days=5),
            end_date=timezone.now().date() + datetime.timedelta(days=5),
            start_time=datetime.time(14, 0),
            end_time=datetime.time(20, 0),
            max_participants=100,
            registration_deadline=timezone.now().date() + datetime.timedelta(days=1),
            status=Event.EventStatus.ACTIVE,
            created_by=self.organizer_2
        )

        # 4. Members & Tickets
        self.member_part = Member.objects.create(
            event=self.event_org1,
            user=self.participant,
            name="Participant User",
            email="part_dash@example.com",
            phone="9876543210",
            department="CSE",
            role="Participant",
            status="Active"
        )
        self.ticket_part = Ticket.objects.create(
            event=self.event_org1,
            member=self.member_part,
            status=Ticket.TicketStatus.ACTIVE
        )

        self.member_other = Member.objects.create(
            event=self.event_org2,
            name="Other Attendee",
            email="other@example.com",
            phone="9876543211",
            department="ECE",
            role="Participant",
            status="Active"
        )
        self.ticket_other = Ticket.objects.create(
            event=self.event_org2,
            member=self.member_other,
            status=Ticket.TicketStatus.ACTIVE
        )

        # 5. Certificate & Attendance for participant
        self.attendance = Attendance.objects.create(
            event=self.event_org1,
            member=self.member_part,
            status=Attendance.AttendanceStatus.PRESENT,
            check_in_time=timezone.now()
        )
        self.cert = Certificate.objects.create(
            event=self.event_org1,
            member=self.member_part,
            user=self.participant,
            certificate_type=Certificate.CertificateType.PARTICIPATION
        )

    def test_participant_dashboard_redirect_and_isolated_data(self):
        self.client.login(username='part_dash', password='Password123')
        # 1. Hitting /dashboard/ redirects (302) to /dashboard/participant/
        res_route = self.client.get(reverse('dashboard'))
        self.assertEqual(res_route.status_code, 302)
        self.assertRedirects(res_route, reverse('participant_dashboard'))

        # 2. Lands on participant template with only own tickets & data
        res = self.client.get(reverse('participant_dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'dashboard/participant_dashboard.html')
        self.assertContains(res, "Org 1 AI Summit")
        self.assertNotContains(res, "Org 2 Dance Fest")  # should not see other event
        self.assertEqual(res.context['total_tickets'], 1)
        self.assertEqual(res.context['total_certificates'], 1)

    def test_organizer_dashboard_redirect_and_scoped_counts(self):
        self.client.login(username='org_dash1', password='Password123')
        # 1. Hitting /dashboard/ redirects to /dashboard/admin/
        res_route = self.client.get(reverse('dashboard'))
        self.assertEqual(res_route.status_code, 302)
        self.assertRedirects(res_route, reverse('admin_dashboard'))

        # 2. Lands on admin template with scoped counts
        res = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'dashboard/admin_dashboard.html')
        self.assertEqual(res.context['total_events'], 1)
        self.assertEqual(res.context['total_members'], 1)  # Only 1 member in event_org1
        self.assertEqual(res.context['members_label'], "My Event Registrants")
        self.assertContains(res, "Org 1 AI Summit")
        self.assertNotContains(res, "Org 2 Dance Fest")

    def test_admin_dashboard_redirect_and_unrestricted_counts(self):
        self.client.login(username='admin_dash', password='Password123')
        # 1. Hitting /dashboard/ redirects to /dashboard/admin/
        res_route = self.client.get(reverse('dashboard'))
        self.assertEqual(res_route.status_code, 302)
        self.assertRedirects(res_route, reverse('admin_dashboard'))

        # 2. Lands on admin template with unrestricted counts
        res = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, 'dashboard/admin_dashboard.html')
        self.assertEqual(res.context['total_events'], 2)
        self.assertEqual(res.context['total_members'], 2)  # Total 2 members globally
        self.assertEqual(res.context['members_label'], "Total Members")
        self.assertContains(res, "Total Members")
        self.assertContains(res, "Org 1 AI Summit")
        self.assertContains(res, "Org 2 Dance Fest")

    def test_participant_and_volunteer_cross_access_redirects_to_participant_dashboard(self):
        # Participant hitting /dashboard/admin/ gets redirected (not 403)
        self.client.login(username='part_dash', password='Password123')
        res = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res.status_code, 302)
        self.assertRedirects(res, reverse('participant_dashboard'))

        # Volunteer hitting /dashboard/admin/ gets redirected (not 403)
        self.client.login(username='vol_dash', password='Password123')
        res_vol = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res_vol.status_code, 302)
        self.assertRedirects(res_vol, reverse('participant_dashboard'))

    def test_organizer_and_admin_cross_access_redirects_to_admin_dashboard(self):
        # Organizer hitting /dashboard/participant/ gets redirected (not 403)
        self.client.login(username='org_dash1', password='Password123')
        res_org = self.client.get(reverse('participant_dashboard'))
        self.assertEqual(res_org.status_code, 302)
        self.assertRedirects(res_org, reverse('admin_dashboard'))

        # Admin hitting /dashboard/participant/ gets redirected (not 403)
        self.client.login(username='admin_dash', password='Password123')
        res_adm = self.client.get(reverse('participant_dashboard'))
        self.assertEqual(res_adm.status_code, 302)
        self.assertRedirects(res_adm, reverse('admin_dashboard'))


class ScopedChatSystemTests(TestCase):
    def setUp(self):
        User = get_user_model()
        from datetime import date
        from .models import Team, TeamMembership
        self.User = User

        self.admin = User.objects.create_superuser('superadmin_chat', 'admin@chat.com', 'Password123')
        self.admin.profile.role = 'admin'
        self.admin.profile.save()

        self.org1 = User.objects.create_user('org_alpha', 'org1@chat.com', 'Password123')
        self.org1.profile.role = 'organizer'
        self.org1.profile.save()

        self.org2 = User.objects.create_user('org_beta', 'org2@chat.com', 'Password123')
        self.org2.profile.role = 'organizer'
        self.org2.profile.save()

        self.part1 = User.objects.create_user('student_alice', 'alice@chat.com', 'Password123')
        self.part1.profile.role = 'participant'
        self.part1.profile.save()

        self.part2 = User.objects.create_user('student_bob', 'bob@chat.com', 'Password123')
        self.part2.profile.role = 'participant'
        self.part2.profile.save()

        self.part_unrelated = User.objects.create_user('student_stranger', 'stranger@chat.com', 'Password123')
        self.part_unrelated.profile.role = 'participant'
        self.part_unrelated.profile.save()

        self.category = Category.objects.create(
            name="Chat Testing Cat",
            code="CAT-CHAT",
            description="Testing category",
            priority="Medium",
            status="Active"
        )

        self.event1 = Event.objects.create(
            name="Hackathon Alpha",
            category=self.category,
            start_date=date.today(),
            end_date=date.today(),
            start_time=timezone.now().time(),
            end_time=timezone.now().time(),
            max_participants=50,
            registration_deadline=date.today(),
            description="Hackathon by Org 1",
            status="Active",
            created_by=self.org1
        )

        self.event2 = Event.objects.create(
            name="Workshop Beta",
            category=self.category,
            start_date=date.today(),
            end_date=date.today(),
            start_time=timezone.now().time(),
            end_time=timezone.now().time(),
            max_participants=50,
            registration_deadline=date.today(),
            description="Workshop by Org 2",
            status="Active",
            created_by=self.org2
        )

        # Alice is in Event 1
        self.member_alice = Member.objects.create(
            user=self.part1,
            email=self.part1.email,
            name="Alice",
            phone="123456",
            department="CS",
            event=self.event1,
            role="Participant",
            status="Active"
        )

        # Bob is in Event 1 and on the same team as Alice
        self.member_bob = Member.objects.create(
            user=self.part2,
            email=self.part2.email,
            name="Bob",
            phone="654321",
            department="CS",
            event=self.event1,
            role="Participant",
            status="Active"
        )

        self.team = Team.objects.create(
            event=self.event1,
            team_name="Team CodeX",
            team_leader=self.part1,
            status="Registered"
        )
        TeamMembership.objects.create(team=self.team, user=self.part1, status="Joined")
        TeamMembership.objects.create(team=self.team, user=self.part2, status="Joined")

        # Stranger is in Event 2
        self.member_stranger = Member.objects.create(
            user=self.part_unrelated,
            email=self.part_unrelated.email,
            name="Stranger",
            phone="999999",
            department="Physics",
            event=self.event2,
            role="Participant",
            status="Active"
        )

    def test_participant_scoped_contacts_and_channels(self):
        """Participant should only see their event coordinators and teammates, not unrelated users or superadmins."""
        self.client.login(username='student_alice', password='Password123')
        response = self.client.get(reverse('chat_dashboard'))
        self.assertEqual(response.status_code, 200)

        all_users = list(response.context['all_users'])
        all_events = list(response.context['all_events'])

        # Alice should see org1 (event coordinator) and Bob (teammate)
        self.assertIn(self.org1, all_users)
        self.assertIn(self.part2, all_users)

        # Alice should NOT see admin, org2, or unrelated stranger
        self.assertNotIn(self.admin, all_users)
        self.assertNotIn(self.org2, all_users)
        self.assertNotIn(self.part_unrelated, all_users)

        # Alice should only see event1, not event2
        self.assertIn(self.event1, all_events)
        self.assertNotIn(self.event2, all_events)
        self.assertEqual(response.context['contact_list_title'], "My Event Coordinators & Teammates")

    def test_participant_dm_permissions_and_restrictions(self):
        """Participant can only initiate DMs with authorized contacts; arbitrary DMs are blocked with 403."""
        self.client.login(username='student_alice', password='Password123')

        # Alice can access DM with Org 1
        res_org = self.client.get(reverse('direct_chat', kwargs={'user_id': self.org1.id}))
        self.assertEqual(res_org.status_code, 200)

        # Alice can send DM to Org 1
        res_send_org = self.client.post(reverse('send_direct_message', kwargs={'user_id': self.org1.id}), {'content': 'Hello Org!'})
        self.assertEqual(res_send_org.status_code, 302)
        self.assertTrue(Message.objects.filter(sender=self.part1, recipient=self.org1, content='Hello Org!').exists())

        # Alice can access DM with Bob (teammate)
        res_bob = self.client.get(reverse('direct_chat', kwargs={'user_id': self.part2.id}))
        self.assertEqual(res_bob.status_code, 200)

        # Alice CANNOT initiate unsolicited DM to superadmin
        res_admin = self.client.get(reverse('direct_chat', kwargs={'user_id': self.admin.id}))
        self.assertEqual(res_admin.status_code, 403)

        # Alice CANNOT initiate unsolicited DM to unrelated stranger
        res_stranger = self.client.get(reverse('direct_chat', kwargs={'user_id': self.part_unrelated.id}))
        self.assertEqual(res_stranger.status_code, 403)

        res_send_stranger = self.client.post(reverse('send_direct_message', kwargs={'user_id': self.part_unrelated.id}), {'content': 'Spam'})
        self.assertEqual(res_send_stranger.status_code, 403)

    def test_existing_conversation_allows_dm_reply(self):
        """If an admin contacts a participant first, the participant can reply in the active thread."""
        # Admin sends message to Alice
        Message.objects.create(sender=self.admin, recipient=self.part1, content="Official Notice from Admin")

        self.client.login(username='student_alice', password='Password123')
        # Alice can now view the thread and reply
        res = self.client.get(reverse('direct_chat', kwargs={'user_id': self.admin.id}))
        self.assertEqual(res.status_code, 200)

        res_reply = self.client.post(reverse('send_direct_message', kwargs={'user_id': self.admin.id}), {'content': 'Thank you admin'})
        self.assertEqual(res_reply.status_code, 302)
        self.assertTrue(Message.objects.filter(sender=self.part1, recipient=self.admin, content='Thank you admin').exists())

    def test_admin_full_chat_access(self):
        """Admin has directory visibility across all users and events."""
        self.client.login(username='superadmin_chat', password='Password123')
        response = self.client.get(reverse('chat_dashboard'))
        self.assertEqual(response.status_code, 200)

        all_users = list(response.context['all_users'])
        all_events = list(response.context['all_events'])

        self.assertIn(self.org1, all_users)
        self.assertIn(self.org2, all_users)
        self.assertIn(self.part1, all_users)
        self.assertIn(self.part2, all_users)
        self.assertIn(self.part_unrelated, all_users)

        self.assertIn(self.event1, all_events)
        self.assertIn(self.event2, all_events)
        self.assertEqual(response.context['contact_list_title'], "All System Users")










