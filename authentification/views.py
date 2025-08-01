from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.core.validators import validate_email
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.sites.shortcuts import get_current_site
from .tokens import account_activation_token

def signup(request):
    message = ""
    if request.method == 'POST':
        first_name = request.POST.get('firstname')
        last_name = request.POST.get('lastname')
        username = request.POST.get('name')
        email = request.POST.get('email')
        passe = request.POST.get('pass')
        repass = request.POST.get('repass')
        
        if passe != repass:
            message = "Les mots de passe ne correspondent pas."
        else:
            try:
                validate_email(email)
                if User.objects.filter(username=username).exists() or User.objects.filter(email=email).exists():
                    message = "Un utilisateur avec le même username ou email existe déjà."
                else:
                    user = User(
                        first_name=first_name,
                        last_name=last_name,
                        username=username,
                        email=email,
                        is_active=False
                    )
                    user.set_password(passe)
                    user.save()

                    current_site = get_current_site(request)
                    subject = 'Activez votre compte Buyhome'
                    message = render_to_string('account_activation_email.html', {
                        'user': user,
                        'domain': current_site.domain,
                        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                        'token': account_activation_token.make_token(user),
                    })
                    send_mail(subject, message, settings.EMAIL_HOST_USER, [email])
                    message = "Merci de vérifier votre email pour confirmer votre compte."
            except Exception as e:
                message = "L'inscription a échoué. Veuillez réessayer."
    return render(request, "signup.html", {"message": message})

def login(request):
    message = ""
    if request.method == 'POST':
        name = request.POST.get("name")
        password = request.POST.get("pass")
        user = authenticate(username=name, password=password)
        if user is not None and user.is_active:
            login(request, user)
            return redirect('sell')
        else:
            message = "Merci de vérifier vos informations."
    return render(request, "login.html", {'message': message})

def is_deconnexion(request):
    logout(request)
    return redirect('login')

def activate(request, uidb64, token):
    try:
        uid = force_text(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and account_activation_token.check_token(user, token):
        user.is_active = True
        user.save()
        login(request, user)
        return redirect('sell')
    else:
        return render(request, 'invalide_token.html')

def password_reset_request(request):
    message = ""
    if request.method == "POST":
        email = request.POST.get("email")
        try:
            validate_email(email)
            user = User.objects.get(email=email)
            current_site = get_current_site(request)
            subject = "Réinitialisez votre mot de passe"
            message = render_to_string('password_reset_email.html', {
                'user': user,
                'domain': current_site.domain,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
            })
            send_mail(subject, message, settings.EMAIL_HOST_USER, [email])
            message = "Un email vous a été envoyé pour réinitialiser votre mot de passe."
        except User.DoesNotExist:
            message = "Aucun utilisateur avec cet email n'existe."
        except Exception as e:
            message = "Une erreur s'est produite. Veuillez réessayer."
    return render(request, "password_reset.html", {"message": message})

def password_reset_confirm(request, uidb64, token):
    try:
        uid = force_text(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == "POST":
            new_password = request.POST.get("new_password")
            confirm_password = request.POST.get("confirm_password")
            if new_password == confirm_password:
                user.set_password(new_password)
                user.save()
                return redirect('login')
            else:
                return render(request, 'password_reset_confirm.html', {'error': 'Les mots de passe ne correspondent pas.'})
        return render(request, 'password_reset_confirm.html')
    else:
        return render(request, 'invalide_token.html')
