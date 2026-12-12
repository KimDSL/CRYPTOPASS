import os
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.metrics import dp

from mobile.services.api_service import ApiService


# IDENTITÉ VISUELLE
BLACK = (0.025, 0.025, 0.03, 1)
GOLD = (0.83, 0.65, 0.25, 1)
WHITE = (1, 1, 1, 1)
GREY = (0.65, 0.65, 0.65, 1)


def create_button(text):
    return Button(
        text=f"[b]{text}[/b]",
        markup=True,
        font_size="16sp",
        color=BLACK,
        background_normal="",
        background_color=GOLD,
        size_hint=(1, None),
        height=dp(55)
    )


def create_input(hint, password=False):
    return TextInput(
        hint_text=hint,
        password=password,
        multiline=False,
        font_size="15sp",
        size_hint=(1, None),
        height=dp(52),
        padding=[dp(12), dp(15)],
        background_normal="",
        background_active="",
        background_color=(0.12, 0.12, 0.13, 1),
        foreground_color=WHITE,
        hint_text_color=GREY,
        cursor_color=GOLD
    )


def create_status():
    return Label(
        text="",
        font_size="13sp",
        color=GOLD,
        size_hint=(1, None),
        height=dp(48)
    )


# ÉCRAN 1 : ACCUEIL
class HomeScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=[dp(25), dp(35), dp(25), dp(35)],
            spacing=dp(20)
        )

        layout.add_widget(Image(
            source="mobile/assets/logo_laracrypt.jpg",
            size_hint=(1, 0.55),
            fit_mode="contain"
        ))

        layout.add_widget(Label(
            text="[b]LARACRYPT[/b]",
            markup=True,
            font_size="32sp",
            color=GOLD,
            size_hint=(1, 0.12)
        ))

        layout.add_widget(Label(
            text="La sécurité numérique, repensée.",
            font_size="15sp",
            color=WHITE,
            size_hint=(1, 0.10)
        ))

        layout.add_widget(BoxLayout())

        button = create_button("COMMENCER")
        button.bind(
            on_release=lambda instance:
            setattr(self.manager, "current", "welcome")
        )
        layout.add_widget(button)

        layout.add_widget(Label(
            text="LARACRYPT • DIGITAL SECURITY",
            font_size="10sp",
            color=GREY,
            size_hint=(1, 0.10)
        ))

        self.add_widget(layout)


# ÉCRAN 2 : BIENVENUE
class WelcomeScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=[dp(25), dp(35), dp(25), dp(35)],
            spacing=dp(22)
        )

        layout.add_widget(Image(
            source="mobile/assets/logo_laracrypt.jpg",
            size_hint=(1, 0.42),
            fit_mode="contain"
        ))

        layout.add_widget(Label(
            text="[b]BIENVENUE[/b]",
            markup=True,
            font_size="28sp",
            color=GOLD,
            size_hint=(1, 0.12)
        ))

        layout.add_widget(Label(
            text="Votre sécurité, votre identité numérique.",
            font_size="15sp",
            color=WHITE,
            size_hint=(1, 0.12)
        ))

        layout.add_widget(BoxLayout())

        login = create_button("SE CONNECTER")
        login.bind(
            on_release=lambda instance:
            setattr(self.manager, "current", "login")
        )
        layout.add_widget(login)

        register = Button(
            text="[b]CRÉER UN COMPTE[/b]",
            markup=True,
            font_size="16sp",
            color=GOLD,
            background_normal="",
            background_color=(0, 0, 0, 0),
            size_hint=(1, None),
            height=dp(55)
        )
        register.bind(
            on_release=lambda instance:
            setattr(self.manager, "current", "register")
        )
        layout.add_widget(register)

        back = Button(
            text="RETOUR",
            font_size="13sp",
            color=GREY,
            background_normal="",
            background_color=(0, 0, 0, 0),
            size_hint=(1, None),
            height=dp(40)
        )
        back.bind(
            on_release=lambda instance:
            setattr(self.manager, "current", "home")
        )
        layout.add_widget(back)

        self.add_widget(layout)


# ÉCRAN 3 : CRÉATION DE COMPTE
class RegisterScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=[dp(25), dp(25), dp(25), dp(25)],
            spacing=dp(13)
        )

        layout.add_widget(Label(
            text="[b]CRÉER UN COMPTE[/b]",
            markup=True,
            font_size="25sp",
            color=GOLD,
            size_hint=(1, 0.14)
        ))

        layout.add_widget(Label(
            text="Rejoignez l'univers LARACRYPT",
            font_size="14sp",
            color=WHITE,
            size_hint=(1, 0.08)
        ))

        self.username = create_input("Nom d'utilisateur")
        layout.add_widget(self.username)

        self.email = create_input("Adresse e-mail")
        layout.add_widget(self.email)

        self.password = create_input("Mot de passe", password=True)
        layout.add_widget(self.password)

        self.confirm_password = create_input(
            "Confirmer le mot de passe",
            password=True
        )
        layout.add_widget(self.confirm_password)

        self.status = create_status()
        layout.add_widget(self.status)

        self.create_button = create_button("S'INSCRIRE")
        self.create_button.bind(on_release=self.create_account)
        layout.add_widget(self.create_button)

        back = Button(
            text="RETOUR",
            color=GREY,
            background_normal="",
            background_color=(0, 0, 0, 0),
            size_hint=(1, None),
            height=dp(45)
        )
        back.bind(
            on_release=lambda instance:
            setattr(self.manager, "current", "welcome")
        )
        layout.add_widget(back)

        self.add_widget(layout)

    def create_account(self, instance):

        username = self.username.text.strip()
        email = self.email.text.strip()
        password = self.password.text
        confirmation = self.confirm_password.text

        if not username or not email or not password or not confirmation:
            self.status.text = "Tous les champs sont obligatoires."
            return

        if len(username) < 3:
            self.status.text = "3 caractères minimum pour le nom."
            return

        if "@" not in email or "." not in email.split("@")[-1]:
            self.status.text = "Adresse e-mail invalide."
            return

        if len(password) < 8:
            self.status.text = "8 caractères minimum pour le mot de passe."
            return

        if password != confirmation:
            self.status.text = "Les mots de passe ne correspondent pas."
            return

        self.create_button.disabled = True
        self.status.text = "Création du compte en cours..."

        app = App.get_running_app()

        app.run_async(
            lambda: app.api.register(username, email, password),
            self.on_register_result
        )

    def on_register_result(self, future):

        self.create_button.disabled = False

        try:
            success, result = future.result()
        except Exception:
            self.status.text = "Une erreur inattendue est survenue."
            return

        if success:
            self.status.text = "Compte créé avec succès !"

            self.password.text = ""
            self.confirm_password.text = ""

            login_screen = self.manager.get_screen("login")
            login_screen.identifier.text = self.username.text.strip()

            self.manager.current = "login"

        else:
            self.status.text = str(result)


# ÉCRAN 4 : CONNEXION
class LoginScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation="vertical",
            padding=dp(25),
            spacing=dp(15)
        )

        layout.add_widget(Label(
            text="[b]SE CONNECTER[/b]",
            markup=True,
            font_size="26sp",
            color=GOLD
        ))

        self.identifier = create_input("Nom d'utilisateur ou e-mail")
        layout.add_widget(self.identifier)

        self.password = create_input("Mot de passe", password=True)
        layout.add_widget(self.password)

        self.status = create_status()
        layout.add_widget(self.status)

        self.login_button = create_button("SE CONNECTER")
        self.login_button.bind(on_release=self.login)
        layout.add_widget(self.login_button)

        back = Button(
            text="RETOUR",
            color=GREY,
            background_normal="",
            background_color=(0, 0, 0, 0),
            size_hint=(1, None),
            height=dp(45)
        )
        back.bind(
            on_release=lambda instance:
            setattr(self.manager, "current", "welcome")
        )
        layout.add_widget(back)

        self.add_widget(layout)

    def login(self, instance):

        identifier = self.identifier.text.strip()
        password = self.password.text

        if not identifier or not password:
            self.status.text = "Remplissez tous les champs."
            return

        self.login_button.disabled = True
        self.status.text = "Connexion en cours..."

        app = App.get_running_app()

        app.run_async(
            lambda: app.api.login(identifier, password),
            self.on_login_result
        )

    def on_login_result(self, future):

        self.login_button.disabled = False

        try:
            success, result = future.result()
        except Exception:
            self.status.text = "Une erreur inattendue est survenue."
            return

        if success:
            token = result.get("access_token")
            user = result.get("user", {})

            if not token or not user.get("id"):
                self.status.text = "Réponse du serveur invalide."
                return

            app = App.get_running_app()

            try:
                app.save_session(token, user)
            except OSError:
                self.status.text = "Impossible de sauvegarder la session."
                return

            self.password.text = ""
            app.show_dashboard(user)

        else:
            error_message = str(result)

            if ("429" in error_message or "Rate limit exceeded" in error_message or "Trop de tentatives" in error_message):
                self.status.text = (
                    "Trop de tentatives de connexion.\n"
                    "Veuillez patienter 3 minutes avant de réessayer."
                )

            elif "401" in error_message or "incorrect" in error_message.lower():
                self.status.text = "Identifiant ou mot de passe incorrect."

            elif "403" in error_message:
                self.status.text = "Votre compte est désactivé."

            elif "inaccessible" in error_message.lower():
                self.status.text = "Serveur inaccessible. Réessayez plus tard."

            else:
                self.status.text = "Une erreur est survenue. Réessayez."

# ÉCRAN 5 : ESPACE PERSONNEL
class DashboardScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.layout = BoxLayout(
            orientation="vertical",
            padding=dp(25),
            spacing=dp(20)
        )

        self.layout.add_widget(Image(
            source="mobile/assets/logo_laracrypt.jpg",
            size_hint=(1, 0.35),
            fit_mode="contain"
        ))

        self.title_label = Label(
            text="[b]MON ESPACE[/b]",
            markup=True,
            font_size="27sp",
            color=GOLD
        )
        self.layout.add_widget(self.title_label)

        self.user_label = Label(
            text="",
            font_size="16sp",
            color=WHITE
        )
        self.layout.add_widget(self.user_label)

        self.layout.add_widget(Label(
            text="Bienvenue dans votre espace sécurisé LARACRYPT.",
            font_size="14sp",
            color=GREY
        ))

        self.layout.add_widget(BoxLayout())

        logout = create_button("SE DÉCONNECTER")
        logout.bind(on_release=self.logout)
        self.layout.add_widget(logout)

        self.add_widget(self.layout)

    def display_user(self, user):
        self.user_label.text = (
            f"Utilisateur : {user.get('username', '')}\n"
            f"E-mail : {user.get('email', '')}"
        )

    def logout(self, instance):
        app = App.get_running_app()
        app.clear_session()
        self.manager.current = "welcome"


# APPLICATION PRINCIPALE
class LARACRYPTApp(App):

    def build(self):

        Window.clearcolor = BLACK
        Window.size = (400, 750)
        self.title = "LARACRYPT"

        self.api = ApiService()
        self.executor = ThreadPoolExecutor(max_workers=2)

        manager = ScreenManager(
            transition=NoTransition()
        )

        manager.add_widget(HomeScreen(name="home"))
        manager.add_widget(WelcomeScreen(name="welcome"))
        manager.add_widget(RegisterScreen(name="register"))
        manager.add_widget(LoginScreen(name="login"))
        manager.add_widget(DashboardScreen(name="dashboard"))

        self.manager = manager

        # Vérification d'une session précédente
        token = self.load_session()

        if token:
            manager.current = "welcome"

            self.run_async(
                lambda: self.api.get_profile(token),
                lambda future: self.on_session_check_result(future)
            )

        return manager

    def run_async(self, function, callback):

        future = self.executor.submit(function)

        def completed(future):
            Clock.schedule_once(
                lambda dt: callback(future),
                0
            )

        future.add_done_callback(completed)

    def save_session(self, token, user):

        session_dir = Path(self.user_data_dir)
        session_dir.mkdir(parents=True, exist_ok=True)

        session_file = session_dir / "session.json"

        session_file.write_text(
            json.dumps({
                "access_token": token,
                "user": user
            }),
            encoding="utf-8"
        )

        try:
            os.chmod(session_file, 0o600)
        except OSError:
            pass

    def load_session(self):

        session_file = Path(self.user_data_dir) / "session.json"

        if not session_file.exists():
            return None

        try:
            session_data = json.loads(
                session_file.read_text(encoding="utf-8")
            )

            token = session_data.get("access_token")

            if not isinstance(token, str) or not token.strip():
                self.clear_session()
                return None

            return token

        except (json.JSONDecodeError, OSError, AttributeError):
            self.clear_session()
            return None

    def restore_session(self, success, result):

        if success:
            user = result.get("user", {})

            if not user.get("id"):
                self.clear_session()
                self.manager.current = "welcome"
                return

            self.show_dashboard(user)

        else:
            error_message = str(result).lower()

            if ("session expirée" in error_message or "jeton invalide" in error_message or "désactivé" in error_message):
                self.clear_session()
                self.manager.current = "welcome"

            else:
                self.manager.current = "welcome"
                login_screen = self.manager.get_screen("login")
                login_screen.status.text = (
                    "Impossible de vérifier votre session. \n"
                    "Vérifiez votre connexion et réessayez."
                )


    def on_session_check_result(self, future):

        try:
            success, result = future.result()
        except Exception:
            self.manager.current = "welcome"
            return

        self.restore_session(success, result)


    def clear_session(self):

        session_file = Path(self.user_data_dir) / "session.json"

        if session_file.exists():
            session_file.unlink()

    def show_dashboard(self, user):

        dashboard = self.manager.get_screen("dashboard")
        dashboard.display_user(user)

        self.manager.current = "dashboard"

    def on_stop(self):
        self.executor.shutdown(wait=False, cancel_futures=True)


if __name__ == "__main__":
    LARACRYPTApp().run()