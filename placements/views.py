from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from collections import defaultdict
import math

from .models import Placement, Company, Report
from .forms import PlacementForm, ReviewForm, ReportForm, SearchForm
from accounts.models import User


def is_coordinator(user):
    return user.is_authenticated and (user.is_coordinator or user.is_admin_user or user.is_superuser)


def is_admin(user):
    return user.is_authenticated and (user.is_admin_user or user.is_superuser)


@login_required
def dashboard(request):
    user = request.user
    context = {'user': user}

    if user.is_student:
        my_placements = Placement.objects.filter(student=user)
        recommendations = get_recommendations(user)
        context.update({
            'my_placements': my_placements,
            'recommendations': recommendations[:5],
            'pending_count': my_placements.filter(status='pending').count(),
            'confirmed_count': my_placements.filter(status='confirmed').count(),
        })
        return render(request, 'placements/student_dashboard.html', context)

    elif user.is_coordinator or user.is_admin_user:
        pending = Placement.objects.filter(status='pending')
        if user.is_coordinator and not user.is_admin_user:
            pending = pending.filter(department__iexact=user.department)
        context.update({
            'pending_placements': pending[:10],
            'pending_count': pending.count(),
            'total_confirmed': Placement.objects.filter(status='confirmed').count(),
            'total_companies': Company.objects.count(),
        })
        return render(request, 'placements/coordinator_dashboard.html', context)

    return render(request, 'placements/student_dashboard.html', context)


@login_required
def add_placement(request):
    if not request.user.is_student and not request.user.is_admin_user:
        messages.error(request, 'Only students can submit placement experiences.')
        return redirect('placements:dashboard')

    if request.method == 'POST':
        form = PlacementForm(request.POST, request.FILES, user=request.user)  # ← supports file upload
        if form.is_valid():
            form.save()
            messages.success(request, 'Your placement has been submitted and is pending verification.')
            return redirect('placements:dashboard')
    else:
        form = PlacementForm(user=request.user)
    return render(request, 'placements/add_placement.html', {'form': form})


@login_required
def placement_list(request):
    form = SearchForm(request.GET or None)
    placements = Placement.objects.filter(status='confirmed').select_related('company', 'student')

    if form.is_valid():
        q = form.cleaned_data.get('q')
        department = form.cleaned_data.get('department')
        course = form.cleaned_data.get('course')
        year = form.cleaned_data.get('year')
        min_rating = form.cleaned_data.get('min_rating')

        if q:
            placements = placements.filter(
                Q(company__name__icontains=q) |
                Q(role__icontains=q) |
                Q(course__icontains=q) |
                Q(experience_note__icontains=q)
            )
        if department:
            placements = placements.filter(department__icontains=department)
        if course:
            placements = placements.filter(course__icontains=course)
        if year:
            placements = placements.filter(year=year)
        if min_rating:
            placements = placements.filter(rating__gte=int(min_rating))

    paginator = Paginator(placements, 12)
    page = request.GET.get('page')
    page_obj = paginator.get_page(page)

    return render(request, 'placements/placement_list.html', {
        'page_obj': page_obj,
        'form': form,
        'total': placements.count()
    })


@login_required
def company_list(request):
    companies = Company.objects.annotate(
        placement_count=Count('placements', filter=Q(placements__status='confirmed')),
        avg_rating=Avg('placements__rating', filter=Q(placements__status='confirmed'))
    ).filter(placement_count__gt=0)

    # Compute Bayesian scores
    global_avg = Placement.objects.filter(status='confirmed').aggregate(avg=Avg('rating'))['avg'] or 3.0
    company_data = []
    for c in companies:
        score = c.bayesian_score(m=5, C=global_avg)
        company_data.append({
            'company': c,
            'score': score,
            'avg_rating': c.average_rating,
            'count': c.review_count,
        })
    company_data.sort(key=lambda x: x['score'], reverse=True)

    return render(request, 'placements/company_list.html', {
        'companies': company_data
    })


@login_required
def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk)
    placements = company.placements.filter(status='confirmed').select_related('student')
    global_avg = Placement.objects.filter(status='confirmed').aggregate(avg=Avg('rating'))['avg'] or 3.0

    return render(request, 'placements/company_detail.html', {
        'company': company,
        'placements': placements,
        'bayesian_score': company.bayesian_score(m=5, C=global_avg),
        'avg_rating': company.average_rating,
        'review_count': company.review_count,
    })


@login_required
def placement_detail(request, pk):
    placement = get_object_or_404(Placement, pk=pk)
    # Only show confirmed publicly, or owner/coordinator can see pending
    if placement.status != 'confirmed':
        if not (request.user == placement.student or is_coordinator(request.user)):
            messages.error(request, 'This placement is not yet verified.')
            return redirect('placements:placement_list')
    return render(request, 'placements/placement_detail.html', {'placement': placement})


@login_required
@user_passes_test(is_coordinator)
def review_queue(request):
    pending = Placement.objects.filter(status='pending').select_related('student', 'company')
    if request.user.is_coordinator and not request.user.is_admin_user:
        pending = pending.filter(department__iexact=request.user.department)
    return render(request, 'placements/review_queue.html', {'placements': pending})


@login_required
@user_passes_test(is_coordinator)
def review_placement(request, pk):
    placement = get_object_or_404(Placement, pk=pk, status='pending')
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            comment = form.cleaned_data['comment']
            placement.coordinator_comment = comment
            placement.reviewed_by = request.user
            placement.reviewed_at = timezone.now()
            if action == 'confirm':
                placement.status = 'confirmed'
                messages.success(request, f'Placement at {placement.company.name} has been confirmed.')
            else:
                placement.status = 'rejected'
                messages.warning(request, f'Placement at {placement.company.name} has been rejected.')
            placement.save()
            return redirect('placements:review_queue')
    else:
        form = ReviewForm()
    return render(request, 'placements/review_placement.html', {
        'placement': placement,
        'form': form
    })


@login_required
def report_placement(request, pk):
    placement = get_object_or_404(Placement, pk=pk, status='confirmed')
    if request.method == 'POST':
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.placement = placement
            report.reported_by = request.user
            report.save()
            messages.success(request, 'Report submitted. A coordinator will review it.')
            return redirect('placements:placement_detail', pk=pk)
    else:
        form = ReportForm()
    return render(request, 'placements/report_placement.html', {
        'placement': placement,
        'form': form
    })


@login_required
def recommendations_view(request):
    recs = get_recommendations(request.user)
    return render(request, 'placements/recommendations.html', {
        'recommendations': recs
    })


def get_recommendations(user, top_n=10):
    """
    Recommend companies based on course and level similarity
    using a simple weighted matching (proxy for cosine similarity on categorical features).
    """
    if not user.course:
        return []

    # Get all confirmed placements
    confirmed = Placement.objects.filter(status='confirmed').select_related('company')

    # Build company profiles: list of (course, level) pairs
    company_profiles = defaultdict(list)
    for p in confirmed:
        company_profiles[p.company_id].append({
            'course': p.course.lower().strip(),
            'level': p.level.strip(),
            'rating': p.rating,
            'role': p.role,
        })

    user_course = user.course.lower().strip() if user.course else ''
    user_level = user.level.strip() if user.level else ''

    scores = []
    for company_id, entries in company_profiles.items():
        # Count matches
        course_matches = sum(1 for e in entries if e['course'] == user_course)
        level_matches = sum(1 for e in entries if e['level'] == user_level)
        total = len(entries)
        if total == 0:
            continue

        # Simple similarity score (normalized)
        course_sim = course_matches / total
        level_sim = level_matches / total
        # Weighted: course is more important
        similarity = 0.7 * course_sim + 0.3 * level_sim

        if similarity <= 0:
            continue

        avg_rating = sum(e['rating'] for e in entries) / total
        company = Company.objects.get(pk=company_id)

        # Build reason
        reasons = []
        if course_matches > 0:
            reasons.append(f"{course_matches} student{'s' if course_matches > 1 else ''} from your course ({user.course})")
        if level_matches > 0 and level_matches != course_matches:
            reasons.append(f"{level_matches} at your level")
        reason = " accepted here. ".join(reasons) + " accepted here." if reasons else "Similar students were accepted here."

        # Sample roles
        roles = list(set(e['role'] for e in entries))[:3]

        scores.append({
            'company': company,
            'similarity': round(similarity, 3),
            'score': round(similarity * avg_rating, 3),
            'reason': reason,
            'match_count': course_matches,
            'avg_rating': round(avg_rating, 2),
            'total_placements': total,
            'sample_roles': roles,
        })

    scores.sort(key=lambda x: x['score'], reverse=True)
    return scores[:top_n]


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    stats = {
        'total_users': User.objects.count(),
        'total_students': User.objects.filter(role='student').count(),
        'total_coordinators': User.objects.filter(role='coordinator').count(),
        'total_placements': Placement.objects.count(),
        'confirmed': Placement.objects.filter(status='confirmed').count(),
        'pending': Placement.objects.filter(status='pending').count(),
        'rejected': Placement.objects.filter(status='rejected').count(),
        'companies': Company.objects.count(),
        'reports': Report.objects.filter(is_resolved=False).count(),
    }
    recent = Placement.objects.select_related('student', 'company').order_by('-created_at')[:10]
    return render(request, 'placements/admin_dashboard.html', {
        'stats': stats,
        'recent': recent
    })