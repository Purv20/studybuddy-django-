from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden, JsonResponse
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

    topics = Topic.objects.annotate(room_count=Count('room')).order_by('-room_count', 'name')[:5]
    all_topics = Topic.objects.all().order_by('name')
    total_rooms_count = Room.objects.count()
    room_count = rooms_qs.count()

    paginator = Paginator(rooms_qs, 5)
    page_number = request.GET.get('page')
    rooms = paginator.get_page(page_number)

    if request.user.is_authenticated:
        joined_rooms = Room.objects.filter(participants=request.user)
        joined_rooms_count = joined_rooms.distinct().count()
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
        joined_rooms_count = 0
        room_messages = Message.objects.none()

    studying_users_qs = User.objects.filter(participants__isnull=False).select_related('profile').distinct()
    total_studying_count = studying_users_qs.count()
    studying_users = studying_users_qs[:4]
    new_cutoff = timezone.now() - timedelta(hours=24)

    context = {
        'rooms': rooms,
        'topics': topics,
        'all_topics': all_topics,
        'total_rooms_count': total_rooms_count,
        'room_count': room_count,
        'room_messages': room_messages,
        'q': q,
        'sort': sort,
        'joined_rooms_count': joined_rooms_count,
        'total_studying_count': total_studying_count,
        'studying_users': studying_users,
        'new_cutoff': new_cutoff,
    }
    return render(request, 'base/home.html', context)

@login_required(login_url='login')
def room(request, pk):
    room = Room.objects.get(id=pk)
    room_messages = room.message_set.all().order_by('created')
    participants = room.participants.all()
    
    if request.method == "POST":
        message = Message.objects.create(
            user=request.user,
            room=room,
            body=request.POST.get('body')
        )
        room.participants.add(request.user)
        return redirect('room', pk=room.id)
    
    
    context = {'room': room, 'room_messages': room_messages,
               'participants': participants}        
    return render(request, 'base/room.html', context)

def userProfile(request, pk):
    user = User.objects.get(id=pk)
    UserProfile.objects.get_or_create(user=user)
    rooms = user.room_set.all()
    room_messages = user.message_set.all()
    topics = Topic.objects.all()
    context = {'user': user, 'rooms': rooms, 'room_messages': room_messages, 'topics': topics}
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
    room = Room.objects.get(id=pk)
    form = RoomForm(instance=room)
    topics = Topic.objects.all()
    if request.user != room.host:
        return HttpResponseForbidden('You are not allowed here!')
    
    if request.method == 'POST':
        topic_name = request.POST.get('topic')
        topic, created = Topic.objects.get_or_create(name=topic_name)
        room.name = request.POST.get('name')
        room.topic = topic
        room.description = request.POST.get('description')
        room.save()
        return redirect('home')
    
    context = {'form': form, 'topics': topics, 'room': room}
    return render(request, 'base/room_form.html', context)

@login_required(login_url='login')
def deleteRoom(request, pk):
    room = Room.objects.get(id=pk)
    
    if request.user != room.host:
        return HttpResponseForbidden('You are not allowed here!')
    
    if request.method == "POST":
        room.delete()
        return redirect('home')
    return render(request, 'base/delete.html', {'obj':room})

@login_required(login_url='login')
def deleteMessage(request, pk):
    message = Message.objects.get(id=pk)
    
    if request.user != message.user:
        return HttpResponseForbidden('You are not allowed here!')
    
    if request.method == "POST":
        message.delete()
        return redirect('home')
    return render(request, 'base/delete.html', {'obj': message})

@login_required(login_url='login')
def updateUser(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)
    form = UserForm(instance=user)
    profile_form = UserProfileForm(instance=profile)
    
    if request.method == "POST":
        form = UserForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid() and profile_form.is_valid():
            form.save()
            profile_form.save()
            return redirect('user-profile', pk=user.id)
        
    return render(request, 'base/update-user.html', {'form': form, 'profile_form': profile_form})

def topicsPage(request):
    q = request.GET.get('q') if request.GET.get('q') != None else ''
    topics = Topic.objects.filter(name__icontains=q)
    return render(request, 'base/topics.html', {'topics': topics})

def activityPage(request):
    room_messages = Message.objects.all()
    paginator = Paginator(room_messages, 10)
    page_number = request.GET.get('page')
    room_messages = paginator.get_page(page_number)
    
    return render(request, 'base/activity.html', {'room_messages': room_messages})