from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserRegisterForm, SubjectForm, NotesForm
from .models import User, Subject, Notes
from django.contrib.auth.forms import AuthenticationForm
from .utils.pdf_processor import process_pdf
import os
from django.conf import settings
def home(request):
	return render(request, 'mainapp/home.html')

def register(request):
	if request.method == 'POST':
		form = UserRegisterForm(request.POST)
		if form.is_valid():
			user = form.save()
			login(request, user)
			if user.role == 'teacher':
				return redirect('teacher_dashboard')
			else:
				return redirect('student_dashboard')
	else:
		form = UserRegisterForm()
	return render(request, 'mainapp/register.html', {'form': form})

def user_login(request):
	if request.method == 'POST':
		form = AuthenticationForm(request, data=request.POST)
		if form.is_valid():
			username = form.cleaned_data.get('username')
			password = form.cleaned_data.get('password')
			user = authenticate(username=username, password=password)
			if user is not None:
				login(request, user)
				if user.role == 'teacher':
					return redirect('teacher_dashboard')
				else:
					return redirect('student_dashboard')
		messages.error(request, 'Invalid username or password.')
	else:
		form = AuthenticationForm()
	return render(request, 'mainapp/login.html', {'form': form})

def user_logout(request):
	logout(request)
	return redirect('home')

@login_required
def teacher_dashboard(request):
	if not request.user.role == 'teacher':
		return redirect('student_dashboard')
	subjects = Subject.objects.filter(created_by=request.user)
	notes = Notes.objects.filter(subject__in=subjects)
	return render(request, 'mainapp/teacher_dashboard.html', {'subjects': subjects, 'notes': notes})

@login_required
def student_dashboard(request):
	if not request.user.role == 'student':
		return redirect('teacher_dashboard')
	subjects = Subject.objects.filter(department=request.user.department, year=request.user.year)
	return render(request, 'mainapp/student_dashboard.html', {'subjects': subjects})

@login_required
def add_subject(request):
	if not request.user.role == 'teacher':
		return redirect('student_dashboard')
	if request.method == 'POST':
		form = SubjectForm(request.POST)
		if form.is_valid():
			subject = form.save(commit=False)
			subject.created_by = request.user
			subject.save()
			return redirect('teacher_dashboard')
	else:
		form = SubjectForm()
	return render(request, 'mainapp/add_subject.html', {'form': form})

@login_required
def edit_subject(request, pk):
	subject = get_object_or_404(Subject, pk=pk, created_by=request.user)
	if request.method == 'POST':
		form = SubjectForm(request.POST, instance=subject)
		if form.is_valid():
			form.save()
			return redirect('teacher_dashboard')
	else:
		form = SubjectForm(instance=subject)
	return render(request, 'mainapp/edit_subject.html', {'form': form, 'subject': subject})

@login_required
def delete_subject(request, pk):
	subject = get_object_or_404(Subject, pk=pk, created_by=request.user)
	if request.method == 'POST':
		subject.delete()
		return redirect('teacher_dashboard')
	return render(request, 'mainapp/delete_subject.html', {'subject': subject})


@login_required
def delete_notes(request, pk):
	note = get_object_or_404(Notes, pk=pk, subject__created_by=request.user)
	if request.method == 'POST':
		note.delete()
		return redirect('teacher_dashboard')
	return render(request, 'mainapp/delete_notes.html', {'note': note})

from django.shortcuts import render, redirect
from .forms import NotesForm

@login_required
def upload_notes(request):
    if request.user.role != 'teacher':
        return redirect('student_dashboard')

    if request.method == 'POST':
        form = NotesForm(request.POST, request.FILES)
        form.fields['subject'].queryset = Subject.objects.filter(created_by=request.user)

        if form.is_valid():
            note = form.save()

            # 🔥 NEW: process PDF
            file_path = note.file.path

            subject_folder = f"subject_{note.subject.id}"
            output_dir = os.path.join(
                settings.MEDIA_ROOT,
                "processed",
                subject_folder,
                f"note_{note.id}"
            )

            faiss_path, chunks_path = process_pdf(file_path, output_dir)

            # save paths
            note.faiss_index_path = faiss_path
            note.chunks_path = chunks_path
            note.save()

            return redirect('teacher_dashboard')

    else:
        form = NotesForm()
        form.fields['subject'].queryset = Subject.objects.filter(created_by=request.user)

    # ✅ KEEP OLD TEMPLATE
    return render(request, 'mainapp/upload_notes.html', {'form': form})