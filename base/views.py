from datetime import timedelta
from urllib.parse import quote
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden, JsonResponse
from django.urls import reverse
from django.core.paginator import Paginator
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.template.loader import render_to_string
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from .models import Room, Topic, Message, UserProfile
from .forms import RoomForm, UserForm, UserProfileForm

# Create your views here.


# rooms = [
#     {'id': 1, 'name': 'Python'},
#     {'id': 2, 'name': 'Javascript'},
#     {'id': 3, 'name': 'C++'},
# ]


def loginPage(request):
    page = 'login'
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username').lower()
        password = request.POST.get('password')
        
        try:
            user = User.objects.get(username=username)
        except:
            messages.error(request, "User does not exist")
            
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Username OR Password does not exist')
        
    context = {'page': page}
    return render(request, 'base/login_register.html', context)

def logoutUser(request):
    logout(request)
    return redirect('home')

def registerPage(request):
    form = UserCreationForm()
    
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.username = user.username.lower()
            user.save()
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'An error occured during registration')
            
    return render(request, 'base/login_register.html', {'form': form})

def _get_sidebar_topics_context(request_user):
    all_topics = list(Topic.objects.annotate(room_count=Count('room')).order_by('-room_count', 'name'))
    topics = all_topics[:5]
    remaining_topics = all_topics[5:]
    total_rooms_count = Room.objects.count()
    if request_user.is_authenticated:
        joined_rooms_count = Room.objects.filter(participants=request_user).distinct().count()
    else:
        joined_rooms_count = 0
    return {
        'topics': topics,
        'remaining_topics': remaining_topics,
        'all_topics': all_topics,
        'total_rooms_count': total_rooms_count,
        'joined_rooms_count': joined_rooms_count,
    }


def home(request):
    q = (request.GET.get('q') or '').strip()
    sort = request.GET.get('sort', 'active')

    rooms_qs = (
        Room.objects.filter(
            Q(topic__name__icontains=q)
            | Q(name__icontains=q)
            | Q(description__icontains=q)
            | Q(host__username__icontains=q)
        )
        .select_related('host', 'host__profile', 'topic')
        .prefetch_related('participants')
        .annotate(
            messages_count=Count('message', distinct=True),
            participants_count=Count('participants', distinct=True),
        )
    )

    if sort == 'newest':
        rooms_qs = rooms_qs.order_by('-created')
    else:
        sort = 'active'
        rooms_qs = rooms_qs.order_by('-updated', '-created')

    sidebar_ctx = _get_sidebar_topics_context(request.user)
    room_count = rooms_qs.count()

    paginator = Paginator(rooms_qs, 5)
    page_number = request.GET.get('page')
    rooms = paginator.get_page(page_number)

    if request.user.is_authenticated:
        joined_rooms = Room.objects.filter(participants=request.user)
        room_messages_qs = Message.objects.filter(room__in=joined_rooms)
        if q:
            room_messages_qs = room_messages_qs.filter(
                Q(room__topic__name__icontains=q) | Q(room__name__icontains=q)
            )
        room_messages = (
            room_messages_qs
            .select_related('user', 'user__profile', 'room', 'room__topic')
            .order_by('-created', '-id')[:10]
        )
    else:
        room_messages = Message.objects.none()

    studying_users_qs = User.objects.filter(participants__isnull=False).select_related('profile').distinct()
    total_studying_count = studying_users_qs.count()
    studying_users = studying_users_qs[:4]
    new_cutoff = timezone.now() - timedelta(hours=24)

    context = {
        'rooms': rooms,
        **sidebar_ctx,
        'room_count': room_count,
        'room_messages': room_messages,
        'q': q,
        'sort': sort,
        'total_studying_count': total_studying_count,
        'studying_users': studying_users,
        'new_cutoff': new_cutoff,
    }
    return render(request, 'base/home.html', context)

@login_required(login_url='login')
def room(request, pk):
    room = get_object_or_404(
        Room.objects.select_related('host', 'host__profile', 'topic'),
        id=pk,
    )
    room_messages = room.message_set.select_related('user', 'user__profile').order_by('created')
    participants = room.participants.select_related('profile').all()

    if request.method == "POST":
        body = (request.POST.get('body') or '').strip()
        if body:
            Message.objects.create(
                user=request.user,
                room=room,
                body=body,
            )
            room.participants.add(request.user)
        return redirect('room', pk=room.id)

    context = {
        'room': room,
        'room_messages': room_messages,
        'participants': participants,
        'all_topics': Topic.objects.all().order_by('name'),
    }
    return render(request, 'base/room.html', context)

def userProfile(request, pk):
    profile_user = get_object_or_404(User.objects.select_related('profile'), id=pk)
    profile, _ = UserProfile.objects.get_or_create(user=profile_user)

    hosted_rooms = (
        Room.objects.filter(host=profile_user)
        .select_related('host', 'host__profile', 'topic')
        .prefetch_related('participants')
        .annotate(
            messages_count=Count('message', distinct=True),
            participants_count=Count('participants', distinct=True),
        )
        .order_by('-updated', '-created')
    )
    joined_rooms = (
        Room.objects.filter(participants=profile_user)
        .exclude(host=profile_user)
        .select_related('host', 'host__profile', 'topic')
        .prefetch_related('participants')
        .annotate(
            messages_count=Count('message', distinct=True),
            participants_count=Count('participants', distinct=True),
        )
        .order_by('-updated', '-created')
    )
    room_messages = (
        Message.objects.filter(user=profile_user)
        .select_related('user', 'user__profile', 'room', 'room__topic')
        .order_by('-created', '-id')[:10]
    )
    replies_count = Message.objects.filter(user=profile_user).count()
    profile_joined_count = Room.objects.filter(participants=profile_user).distinct().count()
    sidebar_ctx = _get_sidebar_topics_context(request.user)

    context = {
        'profile_user': profile_user,
        'profile': profile,
        'rooms': hosted_rooms,
        'joined_rooms': joined_rooms,
        'hosted_rooms_count': hosted_rooms.count(),
        'profile_joined_count': profile_joined_count,
        'replies_count': replies_count,
        'room_messages': room_messages,
        'new_cutoff': timezone.now() - timedelta(hours=24),
        **sidebar_ctx,
    }
    if request.user.is_authenticated and request.user == profile_user:
        context['user_form'] = UserForm(instance=profile_user)
        context['profile_form'] = UserProfileForm(instance=profile)
    return render(request, 'base/profile.html', context)


@login_required(login_url='login')
def createRoom(request):
    form = RoomForm()
    topics = Topic.objects.all().order_by('name')
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()
        topic_name = (request.POST.get('topic') or '').strip()
        description = (request.POST.get('description') or '').strip()

        errors = {}
        if not name:
            errors['name'] = 'Room name is required.'
        elif len(name) > 200:
            errors['name'] = 'Room name must be 200 characters or fewer.'

        if not topic_name:
            errors['topic'] = 'Please select or enter a topic.'
        elif len(topic_name) > 200:
            errors['topic'] = 'Topic name must be 200 characters or fewer.'

        if errors:
            if is_ajax:
                return JsonResponse({'success': False, 'errors': errors}, status=400)
            for err in errors.values():
                messages.error(request, err)
            return render(request, 'base/room_form.html', {'form': form, 'topics': topics})

        topic, _ = Topic.objects.get_or_create(name=topic_name)
        room = Room.objects.create(
            host=request.user,
            topic=topic,
            name=name,
            description=description,
        )
        room.participants.add(request.user)

        if is_ajax:
            room.messages_count = 0
            room.participants_count = 1
            card_html = render_to_string(
                'base/_room_card.html',
                {'room': room, 'new_cutoff': timezone.now() - timedelta(hours=24)},
                request=request,
            )
            return JsonResponse({
                'success': True,
                'card_html': card_html,
                'room_id': room.id,
                'room_count': Room.objects.count(),
                'joined_rooms_count': Room.objects.filter(participants=request.user).distinct().count(),
            })

        return redirect('room', pk=room.pk)

    context = {'form': form, 'topics': topics}
    return render(request, 'base/room_form.html', context)


@login_required(login_url='login')
def joinRoom(request, pk):
    room = get_object_or_404(Room, id=pk)
    if request.method == 'POST':
        room.participants.add(request.user)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'joined': True,
                'participants_count': room.participants.count(),
                'joined_rooms_count': Room.objects.filter(participants=request.user).distinct().count(),
            })
        return redirect('room', pk=room.id)
    return redirect('room', pk=room.id)

@login_required(login_url='login')
def updateRoom(request, pk):
    room = get_object_or_404(Room, id=pk)
    form = RoomForm(instance=room)
    topics = Topic.objects.all().order_by('name')
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.user != room.host:
        if is_ajax:
            return JsonResponse({'success': False, 'error': 'You are not allowed here!'}, status=403)
        return HttpResponseForbidden('You are not allowed here!')

    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()
        topic_name = (request.POST.get('topic') or '').strip()
        description = (request.POST.get('description') or '').strip()

        errors = {}
        if not name:
            errors['name'] = 'Room name is required.'
        elif len(name) > 200:
            errors['name'] = 'Room name must be 200 characters or fewer.'

        if not topic_name:
            errors['topic'] = 'Please select or enter a topic.'
        elif len(topic_name) > 200:
            errors['topic'] = 'Topic name must be 200 characters or fewer.'

        if errors:
            if is_ajax:
                return JsonResponse({'success': False, 'errors': errors}, status=400)
            for err in errors.values():
                messages.error(request, err)
            return render(request, 'base/room_form.html', {'form': form, 'topics': topics, 'room': room})

        topic, _ = Topic.objects.get_or_create(name=topic_name)
        room.name = name
        room.topic = topic
        room.description = description
        room.save()

        if is_ajax:
            return JsonResponse({
                'success': True,
                'room': {
                    'id': room.id,
                    'name': room.name,
                    'topic_name': topic.name,
                    'topic_url': f"{reverse('home')}?q={quote(topic.name)}",
                    'description': room.description,
                },
            })
        return redirect('room', pk=room.id)

    context = {'form': form, 'topics': topics, 'room': room}
    return render(request, 'base/room_form.html', context)


@login_required(login_url='login')
def deleteRoom(request, pk):
    room = get_object_or_404(Room, id=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.user != room.host:
        if is_ajax:
            return JsonResponse({'success': False, 'error': 'You are not allowed here!'}, status=403)
        return HttpResponseForbidden('You are not allowed here!')

    if request.method == "POST":
        room.delete()
        if is_ajax:
            return JsonResponse({'success': True, 'redirect_url': reverse('home')})
        return redirect('home')
    return render(request, 'base/delete.html', {'obj': room})


@login_required(login_url='login')
def deleteMessage(request, pk):
    message = get_object_or_404(Message, id=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.user != message.user:
        if is_ajax:
            return JsonResponse({'success': False, 'error': 'You are not allowed here!'}, status=403)
        return HttpResponseForbidden('You are not allowed here!')

    if request.method == "POST":
        room_obj = message.room
        message_id = message.id
        message.delete()
        if is_ajax:
            return JsonResponse({
                'success': True,
                'message_id': message_id,
                'room_messages_count': room_obj.message_set.count(),
            })
        return redirect('home')
    return render(request, 'base/delete.html', {'obj': message})


@login_required(login_url='login')
def updateUser(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)
    form = UserForm(instance=user)
    profile_form = UserProfileForm(instance=profile)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.method == "POST":
        form = UserForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid() and profile_form.is_valid():
            form.save()
            profile_form.save()
            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'profile': {
                        'name': profile.name or user.username,
                        'username': user.username,
                        'email': user.email,
                        'bio': profile.bio or '',
                        'avatar_url': profile.avatar.url if profile.avatar else '',
                    },
                })
            return redirect('user-profile', pk=user.id)

        if is_ajax:
            errors = {}
            for field, msgs in form.errors.items():
                errors[field] = msgs[0]
            for field, msgs in profile_form.errors.items():
                errors[field] = msgs[0]
            return JsonResponse({'success': False, 'errors': errors}, status=400)

    return render(request, 'base/update-user.html', {'form': form, 'profile_form': profile_form})


def searchSuggestions(request):
    q = (request.GET.get('q') or '').strip()
    if not q:
        return JsonResponse({'topics': [], 'rooms': [], 'people': []})

    topics = (
        Topic.objects.filter(name__icontains=q)
        .annotate(room_count=Count('room'))
        .order_by('-room_count', 'name')[:5]
    )
    rooms = (
        Room.objects.filter(
            Q(name__icontains=q) | Q(topic__name__icontains=q) | Q(description__icontains=q)
        )
        .select_related('topic', 'host')
        .order_by('-updated', '-created')[:5]
    )
    people = (
        User.objects.filter(Q(username__icontains=q) | Q(profile__name__icontains=q))
        .select_related('profile')
        .order_by('username')[:5]
    )

    home_url = reverse('home')
    return JsonResponse({
        'topics': [
            {
                'id': t.id,
                'name': t.name,
                'room_count': t.room_count,
                'url': f"{home_url}?q={quote(t.name)}",
            }
            for t in topics
        ],
        'rooms': [
            {
                'id': r.id,
                'name': r.name,
                'topic_name': r.topic.name if r.topic else '',
                'host_username': r.host.username if r.host else 'Unknown',
                'url': reverse('room', args=[r.id]),
            }
            for r in rooms
        ],
        'people': [
            {
                'id': u.id,
                'username': u.username,
                'display_name': (u.profile.name if hasattr(u, 'profile') and u.profile.name else u.username),
                'avatar_url': (u.profile.avatar.url if hasattr(u, 'profile') and u.profile.avatar else ''),
                'url': reverse('user-profile', args=[u.id]),
            }
            for u in people
        ],
    })

def activityPage(request):
    room_messages = Message.objects.all()
    paginator = Paginator(room_messages, 10)
    page_number = request.GET.get('page')
    room_messages = paginator.get_page(page_number)
    
    return render(request, 'base/activity.html', {'room_messages': room_messages})