"""LARACRYPT - Authenticator 2FA hors ligne.

Simulation d'une application d'authentification à deux facteurs (type
Google Authenticator) entièrement hors ligne :

  Module 1 - AuthLock            : verrouillage local (inscription /
                                   connexion e-mail ou nom d'utilisateur)
  Module 2 - AuthenticatorVault  : comptes enrôlés et codes 6 chiffres
                                   renouvelés toutes les 30 secondes,
                                   dérivés de RSA, ElGamal ou du sac à
                                   dos de Merkle-Hellman
  Module 3 - QRBridge            : génération et lecture de QR codes
                                   d'enrôlement (repli : saisie manuelle)
  Module 4 - ServerVerifier      : simulateur de service distant qui
                                   enrôle et vérifie les codes

Persistance : SQLite locale (aucun serveur, aucune base distante).
"""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.checkbox import CheckBox
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import AsyncImage, Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle

from mobile.db import AppDatabase
from mobile import otp_engine
from mobile import verifier as otp_verifier
from mobile import backup as backup_lib
from mobile import i18n
from mobile import qr_bridge
from mobile import transfer as qr_transfer
from mobile import benchmark
from mobile import icons

ALGO_LABELS = {
    "RSA": "RSA",
    "ELGAMAL": "ElGamal",
    "KNAPSACK": "Merkle-Hellman",
}

# Palette du cahier UI/UX LARACRYPT (valeurs hex exactes).
THEMES = {
    "clair": {
        "BACKGROUND": (0.969, 0.973, 0.980, 1),   # F7F8FA
        "CARD": (1, 1, 1, 1),                     # FFFFFF
        "FIELD": (0.949, 0.957, 0.969, 1),        # champ #F2F4F7
        "TEXT": (0.090, 0.169, 0.271, 1),         # 172B45
        "GREY": (0.408, 0.451, 0.525, 1),         # 687386
        "BORDER": (0.867, 0.886, 0.910, 1),       # DDE2E8
    },
    "sombre": {
        "BACKGROUND": (0.063, 0.075, 0.094, 1),   # 101318
        "CARD": (0.110, 0.133, 0.169, 1),         # 1C222B
        "FIELD": (0.165, 0.192, 0.231, 1),
        "TEXT": (0.957, 0.965, 0.976, 1),         # F4F6F9
        "GREY": (0.663, 0.698, 0.749, 1),         # A9B2BF
        "BORDER": (0.188, 0.224, 0.275, 1),       # 303946
    },
}

# Couleur principale : bleu 2670D9 (clair) / 4285E8 (sombre).
ACCENTS = {
    "clair": (0.149, 0.439, 0.851, 1),
    "sombre": (0.259, 0.522, 0.910, 1),
}

# Texte posé sur un fond accentué (bleu) : blanc.
ACCENT_TEXT = {
    "clair": (1, 1, 1, 1),
    "sombre": (1, 1, 1, 1),
}

STATUS_OK = (0.149, 0.608, 0.404, 1)     # 269B67
STATUS_WARN = (0.894, 0.604, 0.208, 1)   # E49A35
STATUS_ERROR = (0.851, 0.294, 0.294, 1)  # D94B4B

# Badges d'algorithme : RSA bleu clair, ElGamal violet clair,
# Merkle-Hellman vert clair (fond, texte) par thème.
BADGE_COLORS = {
    "RSA": {
        "clair": ((0.839, 0.902, 0.984, 1), (0.114, 0.310, 0.620, 1)),
        "sombre": ((0.145, 0.235, 0.376, 1), (0.565, 0.753, 0.965, 1)),
    },
    "ELGAMAL": {
        "clair": ((0.906, 0.871, 0.980, 1), (0.357, 0.243, 0.659, 1)),
        "sombre": ((0.235, 0.196, 0.361, 1), (0.784, 0.706, 0.961, 1)),
    },
    "KNAPSACK": {
        "clair": ((0.851, 0.949, 0.890, 1), (0.118, 0.478, 0.298, 1)),
        "sombre": ((0.153, 0.278, 0.216, 1), (0.557, 0.847, 0.690, 1)),
    },
}

_current_theme = {"mode": "clair"}


def theme_colors():
    return THEMES[_current_theme["mode"]]


def accent_color():
    return ACCENTS[_current_theme["mode"]]


ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "mobile", "assets")

# Police d'icônes Material Design Icons (embarquée, hors ligne).
LabelBase.register(name=icons.FONT_NAME, fn_regular=icons.font_path())


# ----------------------------------------------------------------------
# Widgets de base
# ----------------------------------------------------------------------

def create_button(text, height=52, font_size=16, accent=False, icon=None):
    """Bouton arrondi ; avec icon=<nom MDI>, icône + texte centrés."""
    text = i18n.tr(text)
    colors = theme_colors()
    text_color = (ACCENT_TEXT[_current_theme["mode"]] if accent
                  else colors["TEXT"])
    btn = Button(
        text="" if icon else text,
        size_hint=(1, None),
        height=dp(height),
        font_size=sp(font_size),
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        color=text_color,
    )

    def paint(widget, *args):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*(accent_color() if accent else colors["CARD"]))
            RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(height / 2)])

    btn.bind(pos=paint, size=paint)

    if icon:
        row = BoxLayout(spacing=dp(8), size_hint=(None, None))
        glyph_label = Label(
            text=icons.glyph(icon), font_name=icons.FONT_NAME,
            font_size=sp(font_size + 4), color=text_color,
            size_hint=(None, 1))
        text_label = Label(text=text, font_size=sp(font_size),
                           bold=accent, color=text_color,
                           size_hint=(None, 1))
        row.add_widget(glyph_label)
        row.add_widget(text_label)

        def sync_row(*_args):
            glyph_label.width = glyph_label.texture_size[0]
            text_label.width = text_label.texture_size[0]
            row.width = glyph_label.width + dp(8) + text_label.width
            row.height = max(glyph_label.texture_size[1],
                             text_label.texture_size[1])

        glyph_label.bind(texture_size=sync_row)
        text_label.bind(texture_size=sync_row)
        content = AnchorLayout()
        content.add_widget(row)
        btn.add_widget(content)
        content.size = btn.size
        content.pos = btn.pos
        btn.bind(pos=content.setter("pos"),
                 size=content.setter("size"))
        btn.label_text = text_label
        btn.glyph_label = glyph_label

    return btn


def create_glyph_button(icon_name, height=46, font_size=20, accent=False):
    """Bouton contenant uniquement une icône."""
    return create_button("", height=height, font_size=font_size,
                         accent=accent, icon=icon_name)


def create_option_card(icon_name, title, description, on_release=None):
    """Grande carte cliquable : icône encadrée, titre, description, flèche."""
    colors = theme_colors()

    class _OptionCard(ButtonBehavior, BoxLayout):
        pass

    card = _OptionCard(orientation="horizontal", size_hint=(1, None),
                       height=dp(84), padding=[dp(14), dp(12)],
                       spacing=dp(14))
    if on_release is not None:
        card.bind(on_release=on_release)

    def paint(widget, *args):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*colors["CARD"])
            RoundedRectangle(pos=widget.pos, size=widget.size,
                             radius=[dp(16)])

    card.bind(pos=paint, size=paint)

    icon_holder = BoxLayout(size_hint=(None, 1), width=dp(52))

    def paint_icon(widget, *args):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*colors["FIELD"])
            RoundedRectangle(pos=widget.pos, size=widget.size,
                             radius=[dp(14)])

    icon_holder.bind(pos=paint_icon, size=paint_icon)
    icon_holder.add_widget(Label(
        text=icons.glyph(icon_name), font_name=icons.FONT_NAME,
        font_size=sp(24), color=accent_color()))
    card.add_widget(icon_holder)

    texts = BoxLayout(orientation="vertical", spacing=dp(2))
    texts.add_widget(create_label(title, 15, bold=True, halign="left"))
    texts.add_widget(create_label(description, 12, color_key="GREY",
                                  halign="left"))
    card.add_widget(texts)

    card.add_widget(Label(
        text=icons.glyph("chevron-right"), font_name=icons.FONT_NAME,
        font_size=sp(22), color=colors["GREY"], size_hint=(None, 1),
        width=dp(28)))
    return card


def create_password_field(hint):
    """Champ mot de passe avec bascule afficher / masquer (icône œil)."""
    row = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
    input_field = create_input(hint, password=True)
    row.add_widget(input_field)
    eye = create_glyph_button("eye", height=46, font_size=18)
    eye.size_hint_x = None
    eye.width = dp(48)
    row.add_widget(eye)

    def toggle(instance):
        input_field.password = not input_field.password
        eye.glyph_label.text = icons.glyph(
            "eye-off" if input_field.password else "eye")

    eye.bind(on_release=toggle)
    return {"row": row, "input": input_field}


def create_badge(algo):
    """Pastille arrondie colorée identifiant l'algorithme du compte."""
    palette = BADGE_COLORS.get(algo, BADGE_COLORS["RSA"])[_current_theme["mode"]]
    pill = BoxLayout(size_hint=(None, 1), width=dp(116))

    def paint(widget, *args):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*palette[0])
            RoundedRectangle(pos=widget.pos, size=widget.size,
                             radius=[dp(10)])

    pill.bind(pos=paint, size=paint)
    label = create_label(ALGO_LABELS.get(algo, algo), 12, bold=True,
                         halign="center")
    label.color = palette[1]
    pill.add_widget(label)
    paint(pill)
    return pill


def create_input(hint, password=False, height=52):
    colors = theme_colors()
    hint = i18n.tr(hint)
    return TextInput(
        hint_text=hint,
        password=password,
        multiline=False,
        size_hint=(1, None),
        height=dp(height),
        font_size=sp(16),
        background_normal="",
        background_active="",
        background_color=colors["FIELD"],
        foreground_color=colors["TEXT"],
        cursor_color=accent_color(),
        hint_text_color=colors["GREY"],
        padding=[dp(14), dp(14), dp(14), dp(14)],
        write_tab=False,
    )


def create_label(text, font_size=16, bold=False, color_key="TEXT", halign="center"):
    text = i18n.tr(text)
    colors = theme_colors()
    lines = text.count("\n") + 1
    label = Label(
        text=text,
        font_size=sp(font_size),
        bold=bold,
        color=colors[color_key],
        halign=halign,
        valign="middle",
        size_hint=(1, None),
        height=dp(int(font_size * 1.35) * lines + 12),
    )
    label.bind(width=lambda w, width: setattr(w, "text_size", (width, None)))
    return label


def create_status():
    label = create_label("", 14, color_key="GREY")
    label.height = dp(36)
    return label


def section_title(text):
    return create_label(text, 14, bold=True, color_key="GREY", halign="left")


def scroll_form(root):
    """Enveloppe un formulaire dans une ScrollView (responsive mobile).

    Sur petit écran ou avec le clavier virtuel, le contenu défile
    verticalement au lieu de masquer les champs et les boutons.
    """
    scroll = ScrollView(do_scroll_x=False)
    root.size_hint_y = None
    root.bind(minimum_height=root.setter("height"))
    scroll.add_widget(root)
    return scroll


def logo_image(size_dp):
    return Image(
        source=os.path.join(ASSETS_DIR, "logo_laracrypt.jpg"),
        size_hint=(None, None),
        size=(dp(size_dp), dp(size_dp)),
        pos_hint={"center_x": 0.5},
    )


# ----------------------------------------------------------------------
# Tâches asynchrones (génération de clés, enrôlement QR)
# ----------------------------------------------------------------------

class Task:
    def __init__(self):
        self.result = None
        self.error = None


# ----------------------------------------------------------------------
# Module 1 - AuthLock : écrans de verrouillage local
# ----------------------------------------------------------------------

class WelcomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        colors = theme_colors()
        root = BoxLayout(orientation="vertical", padding=dp(32), spacing=dp(14))

        root.add_widget(Label(size_hint=(1, 0.8)))
        root.add_widget(logo_image(150))

        root.add_widget(create_label("Bienvenue dans\nLARACRYPT", 28, bold=True))
        root.add_widget(create_label(
            "Votre authentificateur cryptographique hors ligne",
            15, color_key="GREY"))
        root.add_widget(create_label(
            "RSA, ElGamal et Sac à dos (Merkle-Hellman)", 13,
            color_key="GREY"))

        root.add_widget(Label(size_hint=(1, 1)))

        self.btn_start = create_button("Commencer", accent=True,
                                       icon="arrow-right")
        self.btn_start.bind(on_release=self.on_start)
        root.add_widget(self.btn_start)

        self.btn_guest = create_button("Utiliser sans compte", height=44,
                                       font_size=14, icon="account")
        self.btn_guest.bind(on_release=self.on_guest)
        root.add_widget(self.btn_guest)

        root.add_widget(Label(size_hint=(1, 0.5)))
        self.add_widget(root)

    def on_pre_enter(self, *args):
        self.btn_start.label_text.text = i18n.tr(
            "Se connecter" if App.get_running_app().db.has_users()
            else "Commencer")

    def on_start(self, instance):
        if App.get_running_app().db.has_users():
            self.manager.current = "login"
        else:
            self.manager.current = "features"

    def on_guest(self, instance):
        app = App.get_running_app()
        app.set_current_user(None)
        app.enter_vault()


class FeaturesScreen(Screen):
    """Page 2 : présentation des fonctionnalités."""

    BLOCKS = [
        ("key-variant", "Authentification cryptographique",
         "Générez vos codes avec RSA, ElGamal et Merkle-Hellman."),
        ("account-group", "Gestion de vos comptes",
         "Centralisez et gérez vos différents comptes dans une seule application."),
        ("qrcode", "Transfert hors ligne",
         "Transférez vos comptes entre téléphones sans connexion Internet."),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(16),
                         size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "welcome"))
        header.add_widget(back)
        label = create_label("Découvrez LARACRYPT", 18, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        for icon_name, title, text in self.BLOCKS:
            row = BoxLayout(size_hint=(1, None), height=dp(72),
                            spacing=dp(14))
            row.add_widget(self._icon_circle(icon_name))
            column = BoxLayout(orientation="vertical", spacing=dp(4),
                               size_hint=(1, None), height=dp(72))
            t = create_label(title, 15, bold=True, halign="left")
            d = create_label(text, 13, color_key="GREY", halign="left")
            column.add_widget(t)
            column.add_widget(d)
            row.add_widget(column)
            root.add_widget(row)

        root.add_widget(create_label("Étape 1 sur 5", 13,
                                     color_key="GREY"))

        btn_prev = create_button("Précédent", icon="chevron-left")
        btn_prev.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                    "welcome"))
        root.add_widget(btn_prev)

        btn_next = create_button("Continuer", accent=True,
                                 icon="chevron-right")
        btn_next.bind(on_release=self.on_continue)
        root.add_widget(btn_next)

        scroll_root.add_widget(root)
        self.add_widget(scroll_root)

    def _icon_circle(self, icon_name, diameter=56):
        """Cercle bleu pâle contenant une icône."""
        holder = BoxLayout(size_hint=(None, None),
                           size=(dp(diameter), dp(diameter)))

        def paint(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*accent_color()[:3], 0.14)
                Ellipse(pos=widget.pos, size=widget.size)

        holder.bind(pos=paint, size=paint)
        holder.add_widget(Label(text=icons.glyph(icon_name),
                                font_name=icons.FONT_NAME,
                                font_size=sp(26),
                                color=accent_color()))
        return holder

    def on_continue(self, instance):
        self.manager.current = "register"


class RegisterScreen(Screen):
    """Page 4 : création du coffre local (mot de passe + robustesse)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(12))

        header = self._header("Sécurisez votre coffre")
        root.add_widget(header)

        root.add_widget(create_label(
            "Créez un mot de passe pour protéger vos comptes et vos "
            "paramètres cryptographiques.", 14, color_key="GREY",
            halign="left"))

        self.field_email = create_input("E-mail")
        self.field_username = create_input("Nom d'utilisateur")
        root.add_widget(self.field_email)
        root.add_widget(self.field_username)
        self.field_password = self._password_field("Mot de passe")
        self.field_confirm = self._password_field("Confirmer le mot de passe")
        root.add_widget(self.field_password["row"])
        root.add_widget(self.field_confirm["row"])

        self.lbl_strength = create_label("", 13, color_key="GREY",
                                         halign="left")
        root.add_widget(self.lbl_strength)
        self.field_password["input"].bind(text=self._on_password_changed)

        self.status = create_status()
        root.add_widget(self.status)

        btn = create_button("Créer mon coffre", accent=True,
                            icon="shield-lock-outline")
        btn.bind(on_release=self.on_submit)
        root.add_widget(btn)
        self.add_widget(scroll_form(root))

    def _header(self, title):
        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=self.go_back)
        header.add_widget(back)
        label = create_label(title, 19, bold=True, halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        return header

    def _password_field(self, hint):
        """Champ mot de passe avec bascule afficher / masquer (icône œil)."""
        row = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        input_field = create_input(hint, password=True)
        row.add_widget(input_field)
        eye = create_glyph_button("eye", height=46, font_size=18)
        eye.size_hint_x = None
        eye.width = dp(48)
        row.add_widget(eye)

        def toggle(instance):
            input_field.password = not input_field.password
            eye.glyph_label.text = icons.glyph(
                "eye-off" if input_field.password else "eye")

        eye.bind(on_release=toggle)
        return {"row": row, "input": input_field}

    @staticmethod
    def _strength(password):
        score = 0
        if len(password) >= 8:
            score += 1
        if len(password) >= 12:
            score += 1
        if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)):
            score += 1
        if any(c.isdigit() for c in password):
            score += 1
        if any(not c.isalnum() for c in password):
            score += 1
        return score

    def _on_password_changed(self, instance, value):
        score = self._strength(value)
        texts = ["Trop court", "Robustesse faible", "Robustesse moyenne",
                 "Bonne robustesse", "Excellente robustesse"]
        colors_ = [STATUS_ERROR, STATUS_ERROR, STATUS_WARN, STATUS_OK,
                   STATUS_OK]
        if not value:
            self.lbl_strength.text = ""
            return
        self.lbl_strength.text = i18n.tr(texts[score])
        self.lbl_strength.color = colors_[score]

    def go_back(self, *_):
        self.manager.current = "features"

    def on_submit(self, instance):
        password = self.field_password["input"].text
        confirm = self.field_confirm["input"].text
        if len(password) < 4:
            self.status.text = i18n.tr("Le mot de passe doit contenir au moins 4 caractères.")
            self.status.color = STATUS_ERROR
            return
        if password != confirm:
            self.status.text = i18n.tr("Les mots de passe ne correspondent pas.")
            self.status.color = STATUS_ERROR
            return

        app = App.get_running_app()
        email = self.field_email.text.strip()
        username = self.field_username.text.strip()
        ok, message = app.db.register_user(email, username, password)
        self.status.text = i18n.tr(message)
        self.status.color = STATUS_OK if ok else STATUS_ERROR
        if ok:
            user = next((u for u in app.db.list_users()
                         if u["email"].lower() == email.lower()), None)
            app.set_current_user(user)
            self.manager.current = "pin"


class AddUserScreen(Screen):
    """Ajout d'un profil utilisateur depuis le menu latéral."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "vault"))
        header.add_widget(back)
        label = create_label("Ajouter un compte utilisateur", 19, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)
        root.add_widget(create_label(
            "Créez un profil local : e-mail, nom d'utilisateur et mot de passe.",
            14, color_key="GREY", halign="left"))
        self.field_email = create_input("E-mail")
        self.field_username = create_input("Nom d'utilisateur")
        self.field_password = create_input("Mot de passe", password=True)
        self.field_confirm = create_input("Confirmer le mot de passe",
                                          password=True)
        self.status = create_status()
        for field in (self.field_email, self.field_username,
                      self.field_password, self.field_confirm, self.status):
            root.add_widget(field)
        root.add_widget(Label(size_hint=(1, 1)))
        btn = create_button("Créer le profil", accent=True,
                            icon="account-group")
        btn.bind(on_release=self.on_submit)
        root.add_widget(btn)
        self.add_widget(scroll_form(root))

    def on_submit(self, instance):
        app = App.get_running_app()
        email = self.field_email.text.strip()
        username = self.field_username.text.strip()
        password = self.field_password.text
        confirm = self.field_confirm.text
        if password != confirm:
            self.status.text = i18n.tr(
                "Les mots de passe ne correspondent pas.")
            self.status.color = STATUS_ERROR
            return
        ok, message = app.db.register_user(email, username, password)
        self.status.text = i18n.tr(message)
        self.status.color = STATUS_OK if ok else STATUS_ERROR
        if not ok:
            return
        user = next((u for u in app.db.list_users()
                     if u["email"].lower() == email.lower()), None)
        app.switch_user(user)


class PinScreen(Screen):
    """Page 5 : code PIN à 4 ou 6 chiffres, stocké haché (jamais en clair)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pin = ""
        self.first_pin = None

        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(10))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "register"))
        header.add_widget(back)
        label = create_label("Ajouter un code PIN", 18, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        self.lbl_hint = create_label(
            "Votre code PIN permettra de déverrouiller rapidement "
            "LARACRYPT. Choisissez 4 ou 6 chiffres.", 14,
            color_key="GREY", halign="left")
        root.add_widget(self.lbl_hint)

        self.lbl_pin = Label(text="", font_size=sp(30), bold=True,
                             color=theme_colors()["TEXT"],
                             size_hint=(1, None), height=dp(54))
        root.add_widget(self.lbl_pin)

        pad = GridLayout(cols=3, spacing=dp(10), size_hint=(1, None),
                         height=dp(300))
        for digit in "123456789":
            pad.add_widget(self._digit_button(digit))
        pad.add_widget(self._digit_button("C"))
        pad.add_widget(self._digit_button("0"))
        pad.add_widget(self._digit_button("back"))
        root.add_widget(pad)

        self.status = create_status()
        root.add_widget(self.status)

        btn = create_button("Continuer", accent=True, icon="chevron-right")
        btn.bind(on_release=self.on_continue)
        root.add_widget(btn)
        self.add_widget(root)

    def _digit_button(self, value):
        if value == "back":
            btn = create_button("", height=64, font_size=22,
                                icon="backspace")
        elif value == "C":
            btn = create_button("C", height=64, font_size=20)
        else:
            btn = create_button(value, height=64, font_size=22)
        btn.bind(on_release=lambda *_: self._on_key(value))
        return btn

    def _on_key(self, value):
        if value == "C":
            self.pin = ""
        elif value == "back":
            self.pin = self.pin[:-1]
        elif len(self.pin) < 6:
            self.pin += value
        self.lbl_pin.text = "•  " * len(self.pin)

    def on_pre_enter(self, *args):
        self.pin = ""
        self.first_pin = None
        self.lbl_pin.text = ""
        self.status.text = ""
        self.lbl_hint.text = i18n.tr(
            "Votre code PIN permettra de déverrouiller rapidement "
            "LARACRYPT. Choisissez 4 ou 6 chiffres.")

    def on_continue(self, instance):
        if len(self.pin) not in (4, 6):
            self.status.text = i18n.tr(
                "Le code doit contenir 4 ou 6 chiffres.")
            self.status.color = STATUS_ERROR
            return
        if self.first_pin is None:
            self.first_pin = self.pin
            self.pin = ""
            self.lbl_pin.text = ""
            self.lbl_hint.text = i18n.tr("Confirmez votre code PIN.")
            self.status.text = ""
            return
        if self.pin != self.first_pin:
            self.first_pin = None
            self.pin = ""
            self.lbl_pin.text = ""
            self.lbl_hint.text = i18n.tr(
                "Les codes ne correspondaient pas. "
                "Choisissez un nouveau code.")
            return
        App.get_running_app().db.set_security("pin", self.first_pin)
        self.status.text = i18n.tr("Code PIN enregistré.")
        self.status.color = STATUS_OK
        self.pin = ""
        self.first_pin = None
        self.lbl_pin.text = ""
        Clock.schedule_once(
            lambda *_: setattr(self.manager, "current", "biometric"), 0.5)


class BiometricScreen(Screen):
    """Page 6 : activation facultative de la biométrie Android."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(14))

        root.add_widget(Label(size_hint=(1, 0.2)))

        icon_holder = BoxLayout(size_hint=(None, None),
                                size=(dp(96), dp(96)),
                                pos_hint={"center_x": 0.5})

        def paint(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*accent_color()[:3], 0.14)
                Ellipse(pos=widget.pos, size=widget.size)

        icon_holder.bind(pos=paint, size=paint)
        glyph_label = Label(text=icons.glyph("fingerprint"),
                            font_name=icons.FONT_NAME, font_size=sp(52),
                            color=accent_color())
        icon_holder.add_widget(glyph_label)
        root.add_widget(icon_holder)

        root.add_widget(create_label("Déverrouillage biométrique", 22, bold=True))
        root.add_widget(create_label(
            "Utilisez votre empreinte digitale pour accéder rapidement "
            "à votre coffre.", 14, color_key="GREY"))
        root.add_widget(create_label(
            "Facultatif : le code PIN et le mot de passe restent toujours "
            "disponibles en secours.", 13, color_key="GREY"))

        root.add_widget(Label(size_hint=(1, 0.4)))

        self.btn_enable = create_button("Activer la biométrie", accent=True,
                                        icon="fingerprint")
        self.btn_enable.bind(on_release=self.on_enable)
        root.add_widget(self.btn_enable)

        btn_later = create_button("Plus tard", icon="chevron-right")
        btn_later.bind(on_release=self.on_later)
        root.add_widget(btn_later)

        self.status = create_status()
        root.add_widget(self.status)
        self.add_widget(root)

    def on_pre_enter(self, *args):
        self.btn_enable.disabled = False
        self.status.text = ""

    def on_enable(self, instance):
        App.get_running_app().save_settings({"biometric": True})
        self.status.text = (i18n.tr("Préférence enregistrée. La biométrie sera "
                            "proposée sur un téléphone compatible."))
        self.status.color = STATUS_OK
        self.btn_enable.disabled = True
        Clock.schedule_once(
            lambda *_: setattr(self.manager, "current", "done"), 1.2)

    def on_later(self, instance):
        App.get_running_app().save_settings({"biometric": False})
        self.manager.current = "done"


class DoneScreen(Screen):
    """Page 7 : configuration terminée."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(14))

        root.add_widget(Label(size_hint=(1, 0.4)))
        check = Label(text=icons.glyph("check-circle"),
                      font_name=icons.FONT_NAME, font_size=sp(84),
                      color=STATUS_OK, size_hint=(1, None),
                      height=dp(110))
        root.add_widget(check)

        root.add_widget(create_label("Votre coffre est prêt !", 24, bold=True))
        root.add_widget(create_label(
            "Vous pouvez maintenant commencer à ajouter vos comptes "
            "dans LARACRYPT.", 15, color_key="GREY"))

        root.add_widget(Label(size_hint=(1, 0.6)))

        btn = create_button("Accéder à mes comptes", accent=True,
                            icon="chevron-right")
        btn.bind(
            on_release=lambda *_: App.get_running_app().enter_vault())
        root.add_widget(btn)
        self.add_widget(root)


class LoginScreen(Screen):
    """Page 30 : coffre verrouillé.

    Déverrouillage par code PIN (si un PIN est défini) ou par identifiant
    et mot de passe. Cinq échecs déclenchent une pause de 30 secondes.
    Aucun code OTP n'est affiché avant le déverrouillage.
    """

    MAX_FAILURES = 5
    THROTTLE_SECONDS = 30

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "welcome"))
        header.add_widget(back)
        label = create_label("Coffre verrouillé", 19, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(logo_image(90))
        self.field_identifier = create_input("E-mail ou nom d'utilisateur")
        self.field_pin = create_input("Code PIN", password=True)
        self.field_pin.input_filter = "int"
        self.field_password = create_input("Mot de passe", password=True)
        self.status = create_status()

        root.add_widget(self.field_identifier)
        root.add_widget(self.field_pin)
        root.add_widget(self.field_password)
        root.add_widget(self.status)
        root.add_widget(Label(size_hint=(1, 1)))

        btn_unlock = create_button("Déverrouiller", accent=True,
                                   icon="lock-open-variant")
        btn_unlock.bind(on_release=self.on_login)
        root.add_widget(btn_unlock)

        self.btn_mode = create_button("Utiliser mon mot de passe", height=44,
                                      font_size=14, icon="swap-horizontal")
        self.btn_mode.bind(on_release=self.on_toggle_mode)
        root.add_widget(self.btn_mode)
        self.add_widget(scroll_form(root))

        self._pin_mode = False
        self._failures = 0
        self._locked_until = 0.0

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        self._pin_mode = app.db.has_security("pin")
        self.field_identifier.text = ""
        self.field_pin.text = ""
        self.field_password.text = ""
        self.status.text = ""
        self._apply_mode()

    def _apply_mode(self):
        app = App.get_running_app()
        has_pin = app.db.has_security("pin")
        if self._pin_mode and not has_pin:
            self._pin_mode = False
        pin_visible = self._pin_mode
        for field, visible in ((self.field_identifier, not pin_visible),
                               (self.field_pin, pin_visible),
                               (self.field_password, not pin_visible)):
            field.opacity = 1 if visible else 0
            field.height = dp(52) if visible else 0
            field.disabled = not visible
        if has_pin:
            self.btn_mode.opacity = 1
            self.btn_mode.height = dp(44)
            self.btn_mode.label_text.text = i18n.tr(
                "Utiliser mon mot de passe" if pin_visible
                else "Utiliser mon code PIN")
        else:
            self.btn_mode.opacity = 0
            self.btn_mode.height = 0

    def on_toggle_mode(self, instance):
        if not App.get_running_app().db.has_security("pin"):
            return
        self._pin_mode = not self._pin_mode
        self.status.text = ""
        self._apply_mode()

    def on_login(self, instance):
        app = App.get_running_app()
        if time.time() < self._locked_until:
            self.status.text = i18n.tr(
                "Trop de tentatives incorrectes. Réessaie dans 30 s.")
            self.status.color = STATUS_ERROR
            return
        if self._pin_mode:
            ok = app.db.check_security("pin", self.field_pin.text)
            message = ("Coffre déverrouillé." if ok
                       else "Code PIN incorrect.")
        else:
            ok, user, message = app.db.verify_login(
                self.field_identifier.text, self.field_password.text)
        if ok:
            self._failures = 0
            if not self._pin_mode and user:
                app.set_current_user(user)
            elif app.get_current_user() is None:
                users = app.db.list_users()
                if users:
                    app.set_current_user(users[0])
            self.status.text = i18n.tr(message)
            self.status.color = STATUS_OK
            Clock.schedule_once(lambda *_: app.enter_vault(), 0.3)
            return
        self._failures += 1
        self.status.text = i18n.tr(message)
        self.status.color = STATUS_ERROR
        self.field_pin.text = ""
        self.field_password.text = ""
        if self._failures >= self.MAX_FAILURES:
            self._failures = 0
            self._locked_until = time.time() + self.THROTTLE_SECONDS
            self.status.text = i18n.tr(
                "Trop de tentatives incorrectes. Réessaie dans 30 s.")
            Clock.schedule_once(self._end_throttle, self.THROTTLE_SECONDS)

    def _end_throttle(self, *_args):
        self._locked_until = 0.0
        if self.status.text == i18n.tr(
                "Trop de tentatives incorrectes. Réessaie dans 30 s."):
            self.status.text = ""


# ----------------------------------------------------------------------
# Module 2 - AuthenticatorVault : coffre des comptes, codes 30 s
# ----------------------------------------------------------------------

class CountdownBar(BoxLayout):
    """Fine barre indiquant le temps restant de la fenêtre de 30 s."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(5)
        self.fraction = 1.0

        with self.canvas:
            Color(0.82, 0.84, 0.88, 1)
            self.track = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(2)])
            Color(*accent_color())
            self.fill = RoundedRectangle(pos=self.pos, size=(0, 0), radius=[dp(2)])

        self.bind(pos=self._repaint, size=self._repaint)

    def _repaint(self, *args):
        self.track.pos = self.pos
        self.track.size = self.size
        self.fill.pos = self.pos
        self.fill.size = (self.width * max(0.0, min(1.0, self.fraction)), self.height)

    def set_fraction(self, fraction):
        self.fraction = fraction
        self._repaint()


class AccountCard(BoxLayout):
    """Carte d'un compte : service, badge algo, code 6 chiffres, rebours."""

    def __init__(self, account, on_delete, on_details=None,
                 width_dp=340, **kwargs):
        super().__init__(**kwargs)
        self.account = account
        self.on_delete = on_delete
        self.on_details = on_details
        self.orientation = "vertical"
        self.padding = dp(16)
        self.spacing = dp(8)
        self.size_hint = (1, None)
        self.height = dp(240)
        self.last_counter = None

        colors = theme_colors()

        def paint(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*colors["CARD"])
                RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(18)])

        self.bind(pos=paint, size=paint)

        top = BoxLayout(size_hint=(1, None), height=dp(26), spacing=dp(8))
        service = create_label(account["service"], 17, bold=True, halign="left")
        service.size_hint_x = 1
        top.add_widget(service)

        top.add_widget(create_badge(account["algo"]))

        self.add_widget(top)

        self.lbl_code = Label(
            text="• • •", font_size=sp(34), bold=True, color=accent_color(),
            size_hint=(1, None), height=dp(50), halign="center",
            valign="center",
        )
        self.add_widget(self.lbl_code)

        self.bar = CountdownBar()
        self.add_widget(self.bar)

        self.lbl_countdown = create_label("", 14, color_key="GREY",
                                          halign="center")
        self.lbl_countdown.height = dp(20)
        self.add_widget(self.lbl_countdown)

        self.lbl_meta = create_label("", 12, color_key="GREY",
                                     halign="center")
        self.lbl_meta.height = dp(18)
        self.add_widget(self.lbl_meta)

        actions = BoxLayout(size_hint=(1, None), height=dp(34),
                            spacing=dp(8))
        btn_copy = create_button("Copier", height=34, font_size=12,
                                 icon="content-copy")
        btn_copy.bind(on_release=lambda *_: self._copy_code())
        actions.add_widget(btn_copy)
        btn_details = create_button("Détails", height=34, font_size=12,
                                    icon="information")
        btn_details.bind(
            on_release=lambda *_: self.on_details(self.account)
            if self.on_details else None)
        actions.add_widget(btn_details)
        btn_delete = create_button("Supprimer", height=34, font_size=12,
                                   icon="delete")
        btn_delete.bind(on_release=lambda *_: self.on_delete(self.account))
        actions.add_widget(btn_delete)
        self.add_widget(actions)

        self.refresh(force=True)

    def _copy_code(self):
        code = self.lbl_code.text.replace(" ", "")
        if code and code not in ("• • •", "erreur", i18n.tr("erreur")):
            copy_with_clear_guard(code)
            self.lbl_meta.text = i18n.tr("Code copié dans le presse-papiers")

    def match_filter(self, query):
        query = (query or "").lower()
        return query in self.account["service"].lower()

    def refresh(self, force=False):
        """Synchronise code, chrono et jauge sur le cycle du compte."""
        now = time.time()
        t, remaining = otp_engine.account_window(
            now, self.account.get("created_at"))
        new_period = force or t != self.last_counter
        if new_period:
            self.last_counter = t
            self.lbl_meta.text = ""
            try:
                result = otp_engine.generate_otp(self.account["algo"],
                                                 self.account["keys"], t)
            except Exception:
                self.lbl_code.text = i18n.tr("erreur")
            else:
                code = result["otp"]
                self.lbl_code.text = f"{code[:3]} {code[3:]}"

        remaining = max(0.0, min(float(otp_engine.WINDOW_SECONDS), remaining))
        self.bar.set_fraction(remaining / otp_engine.WINDOW_SECONDS)
        self.lbl_countdown.text = f"{remaining:.1f} s"


def avatar_circle(text, size_dp=40):
    """Pastille circulaire avec les initiales d'un profil."""
    box = BoxLayout(size_hint=(None, None), size=(dp(size_dp), dp(size_dp)))
    box.add_widget(Label(text=text, bold=True,
                         font_size=sp(size_dp * 0.38), color=(1, 1, 1, 1)))

    def paint(widget, *args):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*accent_color())
            Ellipse(pos=widget.pos, size=widget.size)

    box.bind(pos=paint, size=paint)
    paint(box)
    return box


def user_initials(user):
    """Initiales d'un profil : username ou préfixe e-mail."""
    if not user:
        return "?"
    name = user.get("username") or user.get("email") or "?"
    cleaned = "".join(ch if ch.isalnum() else " " for ch in name)
    parts = cleaned.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].upper()


def user_row(user, on_press):
    """Ligne cliquable d'un profil (pastille + nom)."""
    button = Button(background_normal="", background_down="",
                    background_color=(0, 0, 0, 0), size_hint_y=None,
                    height=dp(48))
    content = BoxLayout(spacing=dp(10))
    content.add_widget(avatar_circle(user_initials(user), 36))
    content.add_widget(create_label(user["username"], 14, halign="left"))
    button.add_widget(content)
    button.bind(pos=content.setter("pos"), size=content.setter("size"))
    button.bind(on_release=lambda *_: on_press(user))
    return button


class SideMenu(FloatLayout):
    """Menu lateral glissant (page 9 du cahier UI/UX)."""

    ITEMS = [
        ("home", "Accueil", "__close"),
        ("plus", "Ajouter un compte", "__add"),
        ("swap-horizontal", "Transférer des comptes", "transfer"),
        ("speedometer", "Comparer les algorithmes", "algorithms"),
        ("shield-check", "Vérificateur cryptographique", "verifier"),
        ("cog", "Paramètres", "settings"),
        ("information", "À propos", "about"),
    ]

    def __init__(self, on_action, **kwargs):
        super().__init__(**kwargs)
        self._on_action = on_action

        dim = Button(
            size_hint=(1, 1), background_normal="",
            background_down="", background_color=(0, 0, 0, 0),
        )
        dim.bind(on_release=lambda *_: self.close())
        self.add_widget(dim)

        self.panel = BoxLayout(orientation="vertical", padding=dp(16),
                               spacing=dp(6), size_hint=(None, 1),
                               width=dp(280), pos=(-dp(280), 0))

        def paint(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*theme_colors()["CARD"])
                Rectangle(pos=widget.pos, size=widget.size)

        self.panel.bind(pos=paint, size=paint)

        header = BoxLayout(orientation="vertical", size_hint=(1, None),
                           height=dp(72), spacing=dp(4))
        header.add_widget(create_label("LARACRYPT", 20, bold=True,
                                       halign="left"))
        header.add_widget(create_label("Coffre déverrouillé", 13,
                                       color_key="GREY", halign="left"))
        self.panel.add_widget(header)

        self.user_box = BoxLayout(orientation="vertical", size_hint_y=None,
                                  spacing=dp(6))
        self.user_box.bind(minimum_height=self.user_box.setter("height"))
        self.panel.add_widget(self.user_box)

        for icon_name, label_text, target in self.ITEMS:
            item = create_button(label_text, height=46, font_size=14,
                                 icon=icon_name)
            item.bind(on_release=lambda *_a, tg=target: self._choose(tg))
            self.panel.add_widget(item)

        self.panel.add_widget(Label(size_hint=(1, 1)))

        self.panel.add_widget(create_label("Version 1.0", 12,
                                           color_key="GREY",
                                           halign="left"))
        btn_lock = create_button("Verrouiller le coffre", height=46,
                                 font_size=14, icon="lock")
        btn_lock.bind(on_release=lambda *_: self._choose("__lock"))
        self.panel.add_widget(btn_lock)

        self.add_widget(self.panel)

    def refresh_user_section(self):
        """Avatar du profil courant, autres profils, ajout de profil."""
        self.user_box.clear_widgets()
        app = App.get_running_app()
        current = app.get_current_user()
        if current:
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(10))
            row.add_widget(avatar_circle(user_initials(current), 44))
            col = BoxLayout(orientation="vertical", spacing=dp(2))
            col.add_widget(create_label(current["username"], 15,
                                        bold=True, halign="left"))
            col.add_widget(create_label(current["email"], 12,
                                        color_key="GREY", halign="left"))
            row.add_widget(col)
            self.user_box.add_widget(row)
        else:
            self.user_box.add_widget(create_label(
                "Aucun profil sélectionné", 13, color_key="GREY",
                halign="left"))
        for user in app.db.list_users():
            if current and user["id"] == current["id"]:
                continue
            self.user_box.add_widget(user_row(user, self._choose_user))
        btn_add = create_button("Ajouter un compte utilisateur",
                                height=44, font_size=13,
                                icon="account-group")
        btn_add.bind(on_release=lambda *_: self._choose("__add_user"))
        self.user_box.add_widget(btn_add)

    def _choose_user(self, user):
        self.close()
        App.get_running_app().switch_user(user)

    def _choose(self, target):
        self.close()
        self._on_action(target)

    def open(self):
        self.refresh_user_section()
        Animation(x=0, duration=0.2, transition="out_quad").start(
            self.panel)

    def close(self):
        panel = self.panel
        anim = Animation(x=-panel.width, duration=0.15,
                         transition="in_quad")
        anim.bind(on_complete=lambda *_: self._remove())
        anim.start(panel)

    def _remove(self):
        parent = self.parent
        if parent is not None:
            parent.remove_widget(self)


class VaultScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.root_layout = BoxLayout(orientation="vertical", padding=dp(16),
                                     spacing=dp(10))

        appbar = BoxLayout(size_hint=(1, None), height=dp(54), spacing=dp(10))
        btn_menu = create_glyph_button("menu", height=46, font_size=22)
        btn_menu.size_hint_x = None
        btn_menu.width = dp(48)
        btn_menu.bind(on_release=self.open_menu)
        appbar.add_widget(btn_menu)
        title = create_label("LARACRYPT", 22, bold=True, halign="left")
        title.size_hint_x = 1
        appbar.add_widget(title)
        self.root_layout.add_widget(appbar)

        search_row = BoxLayout(size_hint=(1, None), height=dp(46),
                               spacing=dp(8))
        search_icon = Label(text=icons.glyph("magnify"),
                            font_name=icons.FONT_NAME, font_size=sp(20),
                            color=theme_colors()["GREY"],
                            size_hint=(None, 1), width=dp(28))
        search_row.add_widget(search_icon)
        self.field_search = create_input("Rechercher des comptes", height=46)
        self.field_search.bind(text=lambda w, t: self.apply_filter(t))
        search_row.add_widget(self.field_search)
        self.root_layout.add_widget(search_row)

        self.list_container = BoxLayout(orientation="vertical", size_hint_y=None,
                                        spacing=dp(12), padding=[0, dp(4)])
        scroll = ScrollView()
        scroll.add_widget(self.list_container)
        self.root_layout.add_widget(scroll)

        self.lbl_empty = create_label(
            "Aucun compte pour l'instant.\n"
            "Utilisez « Ajouter un compte » ci-dessous.",
            15, color_key="GREY")
        self.root_layout.add_widget(self.lbl_empty)

        self.btn_add = create_button("Ajouter un compte", height=dp(56),
                                     font_size=15, accent=True,
                                     icon="plus")
        self.btn_add.bind(on_release=self.open_add_sheet)
        self.root_layout.add_widget(self.btn_add)

        self.ad_slot = BoxLayout(size_hint=(1, None), height=dp(44))
        self.ad_slot.add_widget(create_label(
            "Publicité · Votre annonce ici", 12, color_key="GREY"))
        self.root_layout.add_widget(self.ad_slot)
        self.add_widget(self.root_layout)

        self.cards = []
        self._tick_event = None
        self.side_menu = SideMenu(self.on_menu_action)
        self._last_activity = time.time()
        self._auto_lock_minutes = 0

    def on_pre_enter(self, *args):
        self._last_activity = time.time()
        try:
            self._auto_lock_minutes = int(
                App.get_running_app().db.get_pref(
                    "auto_lock_minutes", "0"))
        except (TypeError, ValueError):
            self._auto_lock_minutes = 0
        self.rebuild()
        if self._tick_event is None:
            self._tick_event = Clock.schedule_interval(self.tick, 0.1)

    def on_leave(self, *args):
        if self._tick_event is not None:
            self._tick_event.cancel()
            self._tick_event = None

    def on_touch_down(self, touch):
        self._last_activity = time.time()
        return super().on_touch_down(touch)

    def tick(self, dt):
        for card in self.cards:
            card.refresh()
        if self._auto_lock_minutes > 0 and (
                time.time() - self._last_activity
                > self._auto_lock_minutes * 60):
            self.lock_app(None)
        return True

    def rebuild(self):
        self.list_container.clear_widgets()
        self.cards = []
        app = App.get_running_app()
        accounts = app.db.list_accounts_for_user(app.current_user_id)

        for account in accounts:
            card = AccountCard(account, self.confirm_delete,
                               on_details=self.open_details)
            self.cards.append(card)
            self.list_container.add_widget(card)

        self.lbl_empty.text = i18n.tr(
            "Aucun compte pour l'instant.\nUtilisez "
            "« Ajouter un compte » ci-dessous."
            if not self.cards else "")
        self.apply_filter(self.field_search.text)

    def apply_filter(self, query):
        visible = 0
        for card in self.cards:
            shown = card.match_filter(query)
            card.height = dp(240) if shown else 0
            card.opacity = 1 if shown else 0
            if shown:
                visible += 1
        self.list_container.height = visible * dp(252)

    def confirm_delete(self, account, on_done=None):
        content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        content.add_widget(create_label("Supprimer ce compte ?", 18,
                                        bold=True))
        content.add_widget(create_label(
            f"« {account['service']} » sera supprimé de ce téléphone, "
            "avec ses paramètres cryptographiques. "
            "Cette action est définitive.", 14, color_key="GREY"))
        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(48))
        btn_no = create_button("Annuler", icon="close")
        btn_yes = create_button("Supprimer", accent=True, icon="delete")
        btns.add_widget(btn_no)
        btns.add_widget(btn_yes)
        content.add_widget(btns)

        popup = Popup(title=i18n.tr("Supprimer ce compte ?"), content=content,
                      size_hint=(0.8, 0.45))
        btn_no.bind(on_release=popup.dismiss)
        btn_yes.bind(
            on_release=lambda *_: self._do_delete(account, popup, on_done))
        popup.open()

    def _do_delete(self, account, popup, on_done=None):
        App.get_running_app().db.delete_account(account["id"])
        popup.dismiss()
        self.rebuild()
        if on_done is not None:
            on_done()

    def open_details(self, account):
        self.manager.get_screen("account_details").open_account(
            account["id"])
        self.manager.current = "account_details"

    def open_add_sheet(self, instance):
        self.manager.current = "add_choice"

    def open_menu(self, instance):
        if self.side_menu.parent is None:
            self.add_widget(self.side_menu)
        self.side_menu.panel.x = -self.side_menu.panel.width
        self.side_menu.open()

    def on_menu_action(self, target):
        if target == "__close":
            return
        if target == "__add":
            self.open_add_sheet(None)
            return
        if target == "__lock":
            self.lock_app(None)
            return
        if target == "__add_user":
            self.manager.current = "add_user"
            return
        self.manager.current = target

    def lock_app(self, instance):
        app = App.get_running_app()
        app.rebuild_interface()
        app.sm.current = "login" if app.db.has_users() else "welcome"


# ----------------------------------------------------------------------
# Page 10 : choix du mode d'ajout d'un compte
# ----------------------------------------------------------------------


class AddChoiceScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: _return_after_add(self.manager))
        header.add_widget(back)
        label = create_label("Ajouter un compte", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(create_label(
            "Choisissez comment ajouter ce compte dans LARACRYPT.",
            14, color_key="GREY", halign="left"))

        root.add_widget(create_option_card(
            "qrcode", "Scanner un code QR",
            "Utilisez l'appareil photo pour scanner un QR code LARACRYPT.",
            self._go_scanner))
        root.add_widget(create_option_card(
            "image-multiple", "Importer depuis la galerie",
            "Choisissez une image contenant un QR code LARACRYPT.",
            self._go_gallery))
        root.add_widget(create_option_card(
            "keyboard", "Saisir les détails du compte",
            "Configurez le compte manuellement et choisissez son algorithme.",
            self._go_manual))

        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(root)

    def _go_scanner(self, *_args):
        scanner = self.manager.get_screen("scanner")
        scanner.auto_import = False
        scanner.scan_mode = "enroll"
        self.manager.current = "scanner"

    def _go_gallery(self, *_args):
        scanner = self.manager.get_screen("scanner")
        scanner.auto_import = True
        scanner.scan_mode = "enroll"
        self.manager.current = "scanner"

    def _go_manual(self, *_args):
        self.manager.current = "add_account"


# ----------------------------------------------------------------------
# Ajout manuel d'un compte
# ----------------------------------------------------------------------

class AddAccountScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._pending = None
        root = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(10))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14, icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: _return_after_add(self.manager))
        header.add_widget(back)
        label = create_label("Saisir les détails du compte", 18, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(section_title("Nom de code"))
        self.field_service = create_input("Ex : Google, GitHub, Banque")
        root.add_widget(self.field_service)

        root.add_widget(section_title("Clé secrète"))
        self.field_identifiant = create_input("Ta clé secrète", password=True)
        root.add_widget(self.field_identifiant)

        root.add_widget(section_title("Algorithme cryptographique"))
        self.spinner_algo = Spinner(
            text="RSA",
            values=("RSA", "ElGamal", "Merkle-Hellman (Sac à dos)"),
            size_hint=(1, None), height=dp(48), font_size=sp(15),
        )
        root.add_widget(self.spinner_algo)

        root.add_widget(create_label(
            "Ta clé secrète sert de graine pour dériver les paramètres "
            "cryptographiques de l'algorithme choisi. Elle est masquée "
            "à l'affichage.",
            13, color_key="GREY", halign="left"))

        self.status = create_status()
        root.add_widget(self.status)
        root.add_widget(Label(size_hint=(1, 1)))

        self.btn_add = create_button("Ajouter au coffre", accent=True,
                                     icon="plus")
        self.btn_add.bind(on_release=self.on_add)
        root.add_widget(self.btn_add)
        self.add_widget(scroll_form(root))

    def _algo_from_spinner(self):
        text = self.spinner_algo.text
        if text.startswith("RSA"):
            return "RSA"
        if text.startswith("ElGamal"):
            return "ELGAMAL"
        return "KNAPSACK"

    def on_add(self, instance):
        service = self.field_service.text.strip()
        identifiant = self.field_identifiant.text.strip()
        if not service:
            self.status.text = i18n.tr("Le nom de code est requis.")
            self.status.color = STATUS_ERROR
            return
        if not identifiant:
            self.status.text = i18n.tr("La clé secrète est requise.")
            self.status.color = STATUS_ERROR
            return

        identifiant = self.field_identifiant.text.strip()
        if _find_duplicate_account(service, identifiant) is not None:
            self.status.text = (
                i18n.tr("Un compte identique (service et identifiant) existe déjà."))
            self.status.color = STATUS_ERROR
            return

        algo = self._algo_from_spinner()
        self._pending = (service, identifiant, algo)
        self.status.text = i18n.tr("Dérivation des paramètres…")
        self.status.color = theme_colors()["GREY"]
        self.btn_add.disabled = True
        App.get_running_app().run_async(otp_engine.keys_from_secret,
                                        self._on_keys_generated, algo,
                                        identifiant)

    def _on_keys_generated(self, task):
        self.btn_add.disabled = False
        if task.error is not None:
            self.status.text = friendly_error("La génération des clés a échoué. Réessaie.", task.error, "generation_cles")
            self.status.color = STATUS_ERROR
            return

        service, identifiant, algo = self._pending
        app = App.get_running_app()
        account_id, message = app.db.add_account(
            service, identifiant, algo, task.result,
            user_id=app.current_user_id)
        if account_id is None:
            self.status.text = message
            self.status.color = STATUS_ERROR
            return

        self.status.text = i18n.tr("Compte ajouté.")
        self.status.color = STATUS_OK
        self.field_service.text = ""
        self.field_identifiant.text = ""
        Clock.schedule_once(lambda *_: _return_after_add(self.manager), 0.4)


# ----------------------------------------------------------------------
# Module 3 - QRBridge : scanner / importer un QR d'enrôlement
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Pages 20 et 21 : details et modification d'un compte
# ----------------------------------------------------------------------

def _short_int(value, max_digits=18):
    """Affiche un grand entier de manière lisible (debut + taille en bits)."""
    text = str(value)
    if len(text) > max_digits:
        text = text[:max_digits] + "..."
    return "%s (%d bits)" % (text, value.bit_length())


def _public_params_text(algo, keys):
    """Paramètres publics uniquement : jamais les secrets (d, x, w)."""
    try:
        if algo == "RSA":
            return ("n : " + _short_int(keys["n"]) + "\n"
                    "e : " + str(keys["e"]))
        if algo == "ELGAMAL":
            return ("p : " + _short_int(keys["p"]) + "\n"
                    "q : " + _short_int(keys["q"]) + "\n"
                    "g : " + _short_int(keys["g"]) + "\n"
                    "y : " + _short_int(keys["y"]))
        if algo == "KNAPSACK":
            return ("b : séquence publique de %d blocs\n"
                    "b[0] : " % len(keys["b"]) + _short_int(keys["b"][0]) + "\n"
                    "b[-1] : " + _short_int(keys["b"][-1]))
    except (KeyError, IndexError, TypeError, AttributeError):
        return "Paramètres indisponibles."
    return "Paramètres indisponibles."


def _set_wrapped(label, text, font_size):
    """Met a jour le texte et la hauteur d'une etiquette multiligne."""
    label.text = text
    lines = text.count("\n") + 1
    label.height = dp(int(font_size * 1.35) * lines + 12)


class AccountDetailsScreen(Screen):
    """Page 20 : details d'un compte et parametres publics."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.account = None
        self._tick_event = None
        self.qr_path = None
        root = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(10))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14, icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=self._back)
        header.add_widget(back)
        label = create_label("Détails du compte", 18, bold=True, halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        scroll_root = BoxLayout(orientation="vertical", size_hint_y=None,
                                spacing=dp(10))
        scroll_root.bind(minimum_height=scroll_root.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(scroll_root)
        root.add_widget(scroll)

        self.lbl_service = create_label("", 22, bold=True,
                                        halign="center")
        scroll_root.add_widget(self.lbl_service)
        self.lbl_identifiant = create_label("", 14, color_key="GREY",
                                            halign="center")
        scroll_root.add_widget(self.lbl_identifiant)

        self.badge_box = BoxLayout(size_hint=(None, None), height=dp(32))
        scroll_root.add_widget(self.badge_box)

        self.lbl_code = Label(text="", font_size=sp(40), bold=True,
                              color=accent_color(), size_hint=(1, None),
                              height=dp(56), halign="center",
                              valign="center")
        scroll_root.add_widget(self.lbl_code)
        self.lbl_remaining = create_label("", 13, color_key="GREY")
        scroll_root.add_widget(self.lbl_remaining)

        scroll_root.add_widget(section_title("Informations"))
        self.lbl_info = create_label("", 14, color_key="GREY", halign="left")
        scroll_root.add_widget(self.lbl_info)

        scroll_root.add_widget(section_title("Paramètres publics"))
        self.lbl_params = create_label("", 14, color_key="GREY", halign="left")
        scroll_root.add_widget(self.lbl_params)
        scroll_root.add_widget(create_label(
            "Les paramètres privés ne sont jamais affichés.", 12,
            color_key="GREY", halign="left"))

        scroll_root.add_widget(section_title("QR de partage"))
        self.qr_image = Image(
            size_hint=(None, None), size=(dp(180), dp(180)),
            allow_stretch=True)
        qr_holder = AnchorLayout(size_hint=(1, None), height=dp(190))
        qr_holder.add_widget(self.qr_image)
        scroll_root.add_widget(qr_holder)
        self.qr_status = create_status()
        scroll_root.add_widget(self.qr_status)

        self.btn_copy = create_button("Copier le code", icon="content-copy")
        self.btn_copy.bind(on_release=self._copy_code)
        root.add_widget(self.btn_copy)

        self.btn_share = create_button("Partager (QR)", icon="qrcode")
        self.btn_share.bind(on_release=self._go_share)
        root.add_widget(self.btn_share)

        self.btn_delete = create_button("Supprimer ce compte", icon="delete")
        self.btn_delete.bind(on_release=self._confirm_delete)
        root.add_widget(self.btn_delete)

        self.add_widget(root)

    def open_account(self, account_id):
        self.account = App.get_running_app().db.get_account(account_id)
        self.qr_path = None
        self.qr_image.source = ""
        self.qr_status.text = ""
        if self.account is not None:
            self._generate_qr()

    def on_pre_enter(self, *args):
        self._fill()
        if self._tick_event is None:
            self._tick_event = Clock.schedule_interval(self._tick, 0.5)

    def on_leave(self, *args):
        if self._tick_event is not None:
            self._tick_event.cancel()
            self._tick_event = None

    def _tick(self, dt):
        self._refresh_code()
        return True

    def _fill(self):
        if self.account is None:
            return
        account = App.get_running_app().db.get_account(self.account["id"])
        if account is None:
            self._back()
            return
        self.account = account
        self.lbl_service.text = account["service"]
        self.lbl_identifiant.text = i18n.tr("Clé : ••••••")
        self.badge_box.clear_widgets()
        self.badge_box.add_widget(create_badge(account["algo"]))
        created = time.strftime("%d/%m/%Y à %H:%M",
                                time.localtime(account["created_at"]))
        updated_at = account.get("updated_at")
        updated = ("jamais" if not updated_at else
                   time.strftime("%d/%m/%Y à %H:%M",
                                 time.localtime(updated_at)))
        _set_wrapped(self.lbl_info,
                     f"Identifiant interne : {account['id']}\n"
                     f"Algorithme : {ALGO_LABELS[account['algo']]}\n"
                     f"Créé le : {created}\n"
                     f"Modifié le : {updated}", 14)
        _set_wrapped(self.lbl_params,
                     _public_params_text(account["algo"],
                                         account["keys"]), 14)
        self._refresh_code()

    def _refresh_code(self):
        if self.account is None:
            return
        now = time.time()
        t, remaining = otp_engine.account_window(
            now, self.account.get("created_at"))
        try:
            result = otp_engine.generate_otp(self.account["algo"],
                                             self.account["keys"], t)
            code = result["otp"]
        except Exception:
            self.lbl_code.text = i18n.tr("erreur")
            return
        self.lbl_code.text = f"{code[:3]} {code[3:]}"
        self.lbl_remaining.text = (
            i18n.tr("Code actuel · renouvellement dans ")
            + f"{remaining:.0f} s")

    def _copy_code(self, *_args):
        code = self.lbl_code.text.replace(" ", "")
        if code and code != "erreur" and code != i18n.tr("erreur"):
            copy_with_clear_guard(code)

    def _generate_qr(self):
        if self.account is None:
            return
        share_dir = os.path.join(App.get_running_app().user_data_dir,
                                 "qr_partages")
        os.makedirs(share_dir, exist_ok=True)
        filename = ("partage_" + qr_bridge.safe_filename(
            self.account["service"]) + "_" + str(int(time.time())) + ".png")
        self.qr_path = os.path.join(share_dir, filename)
        try:
            qr_bridge.encode_share_png(self.account, self.qr_path)
        except Exception as error:
            self.qr_path = None
            self.qr_image.source = ""
            self.qr_status.text = (
                i18n.tr("Échec de génération du QR code.")
                + f" ({type(error).__name__}: {error})")
            self.qr_status.color = STATUS_ERROR
            return
        self.qr_image.source = self.qr_path
        self.qr_image.reload()
        self.qr_status.text = i18n.tr("QR code généré et chiffré.")
        self.qr_status.color = STATUS_OK

    def _go_share(self, *_args):
        self.manager.get_screen("account_share").open_account(
            self.account["id"])
        self.manager.current = "account_share"

    def _confirm_delete(self, *_args):
        vault = self.manager.get_screen("vault")
        vault.confirm_delete(self.account, on_done=self._back)

    def _back(self, *_args):
        self.manager.current = "vault"



class ShareQRScreen(Screen):
    """Page 13 : QR code pour partager la configuration d'un compte.

    Le QR code est genere automatiquement et chiffre avec la cle secrete
    du compte : aucun mot de passe supplementaire a saisir.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.account = None
        self.qr_path = None
        root = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(10))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14, icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=self._back)
        header.add_widget(back)
        label = create_label("Partager la configuration", 18, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        self.lbl_recap = create_label("", 14, color_key="GREY", halign="left")
        root.add_widget(self.lbl_recap)

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", spacing=dp(10),
                         size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        scroll.add_widget(body)

        body.add_widget(create_label(
            "Le QR code est chiffré avec la clé secrète du compte. Sur "
            "l'autre téléphone, saisis cette clé pour importer la "
            "configuration.", 12, color_key="GREY", halign="left"))

        self.qr_image = Image(size_hint=(None, None), size=(dp(230), dp(230)),
                              pos_hint={"center_x": 0.5}, allow_stretch=True)
        body.add_widget(self.qr_image)

        self.status = create_status()
        body.add_widget(self.status)

        actions = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(52))
        self.btn_save = create_button("Enregistrer l'image",
                                      icon="content-save")
        self.btn_save.bind(on_release=self.on_save)
        actions.add_widget(self.btn_save)
        self.btn_full = create_button("Plein écran", icon="eye")
        self.btn_full.bind(on_release=self.on_fullscreen)
        actions.add_widget(self.btn_full)
        body.add_widget(actions)

        root.add_widget(scroll)
        self.add_widget(root)

    def open_account(self, account_id):
        self.account = App.get_running_app().db.get_account(account_id)
        if self.account is not None:
            self.lbl_recap.text = (f"{self.account['service']} · "
                                   f"{i18n.tr('Clé : ••••••')} · "
                                   f"{ALGO_LABELS[self.account['algo']]}")
        self.qr_path = None
        self.qr_image.source = ""
        self.status.text = ""
        self._generate_qr()

    def _generate_qr(self):
        if self.account is None:
            return
        secret = (self.account.get("identifiant") or "").strip()
        if not secret:
            self.status.text = i18n.tr("La clé secrète du compte est vide.")
            self.status.color = STATUS_ERROR
            return
        try:
            share_dir = os.path.join(App.get_running_app().user_data_dir,
                                     "qr_partages")
            os.makedirs(share_dir, exist_ok=True)
            filename = ("partage_"
                        f"{qr_bridge.safe_filename(self.account['service'])}"
                        f"_{int(time.time())}.png")
            self.qr_path = os.path.join(share_dir, filename)
            qr_bridge.encode_share_png(self.account, self.qr_path)
        except Exception as error:
            self.qr_path = None
            try:
                from kivy.logger import Logger
                Logger.exception("Génération QR partage: %s", error)
            except Exception:
                pass
            self.status.text = (
                i18n.tr("Échec de génération du QR code.")
                + f" ({type(error).__name__}: {error})")
            self.status.color = STATUS_ERROR
            return
        self.qr_image.source = self.qr_path
        self.qr_image.reload()
        self.status.text = i18n.tr("QR code généré et chiffré.")
        self.status.color = STATUS_OK

    def on_save(self, *_args):
        if not self.qr_path or not os.path.exists(self.qr_path):
            self.status.text = i18n.tr("Générez d'abord le QR code.")
            self.status.color = STATUS_ERROR
            return
        self.status.text = i18n.tr("Image enregistrée dans : ") + self.qr_path
        self.status.color = STATUS_OK

    def on_fullscreen(self, *_args):
        if not self.qr_path or not os.path.exists(self.qr_path):
            self.status.text = i18n.tr("Générez d'abord le QR code.")
            self.status.color = STATUS_ERROR
            return
        content = BoxLayout()
        content.add_widget(Image(source=self.qr_path, allow_stretch=True))
        popup = Popup(title=i18n.tr("Partager la configuration"), content=content,
                      size_hint=(0.9, 0.9))
        popup.open()

    def _back(self, *_args):
        if self.account is not None:
            self.manager.get_screen("account_details").open_account(
                self.account["id"])
        self.manager.current = "account_details"



class ScanFrame(FloatLayout):
    """Cadre de scan : coins arrondis et ligne horizontale animée."""

    scan_y = NumericProperty(0.0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            self._frame_color = Color(*accent_color())
            self._frame = Line(rounded_rectangle=(0, 0, 0, 0, dp(12)),
                               width=dp(1.5))
            self._line_color = Color(*accent_color())
            self._scan_line = Line(points=[], width=dp(2))
        self.bind(pos=self._sync, size=self._sync, scan_y=self._sync)
        anim = Animation(scan_y=1.0, duration=1.4, transition="in_out_sine")
        anim += Animation(scan_y=0.0, duration=1.4, transition="in_out_sine")
        anim.repeat = True
        self._anim = anim

    def on_parent(self, *_args):
        if self.parent is not None:
            self._anim.start(self)
        else:
            self._anim.cancel(self)

    def _sync(self, *_args):
        side = min(self.width, self.height) * 0.72
        x = self.center_x - side / 2
        y = self.center_y - side / 2
        self._frame.rounded_rectangle = (x, y, side, side, dp(12))
        line_y = y + self.scan_y * side
        self._scan_line.points = [x + dp(8), line_y, x + side - dp(8), line_y]


class ScannerScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.zbarcam = None
        self.auto_import = False
        self.scan_mode = "enroll"
        root = FloatLayout()

        self.camera_slot = FloatLayout(size_hint=(1, 1))
        root.add_widget(self.camera_slot)

        controls = BoxLayout(orientation="vertical", padding=dp(16),
                             spacing=dp(10), size_hint=(1, 1))
        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14, icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: self.manager.current and
                  setattr(self.manager, "current", _add_back_target()))
        header.add_widget(back)
        label = create_label("Scanner un code QR", 18, bold=True, halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        controls.add_widget(header)
        controls.add_widget(Widget(size_hint=(1, 1)))

        self.btn_camera = create_button("Scanner avec la caméra",
                                        icon="camera")
        self.btn_camera.bind(on_release=self._start_camera_clicked)
        controls.add_widget(self.btn_camera)

        self.btn_import = create_button("Importer une image du code QR", accent=True,
                                        icon="image-multiple")
        self.btn_import.bind(on_release=self.open_filechooser)
        controls.add_widget(self.btn_import)

        self.status = create_status()
        controls.add_widget(self.status)
        root.add_widget(controls)
        self.add_widget(root)

    def on_pre_enter(self, *args):
        self.status.text = ""
        if self.auto_import:
            self.auto_import = False
            self._stop_camera()
            Clock.schedule_once(lambda *_: self.open_filechooser(None), 0.3)
            return
        if qr_bridge.has_decoder():
            self._try_start_camera()
        else:
            self._stop_camera()
            self.status.text = i18n.tr(
                "Décodeur QR indisponible sur cet appareil.")
            self.status.color = STATUS_ERROR

    def on_leave(self, *args):
        self._stop_camera()

    def _try_start_camera(self):
        self._stop_camera()
        try:
            from kivy_garden.zbarcam import ZBarCam
            self.zbarcam = ZBarCam()
            self.zbarcam.bind(symbols=self._on_symbols)
            self.zbarcam.size_hint = (1, 1)
            self.camera_slot.add_widget(self.zbarcam)
            self.camera_slot.add_widget(ScanFrame())
        except Exception:
            self._stop_camera()
            self.status.text = i18n.tr(
                "Caméra indisponible sur cet appareil.")
            self.status.color = STATUS_ERROR

    def _stop_camera(self):
        camera = self.zbarcam
        self.zbarcam = None
        if camera is not None:
            try:
                camera.stop()
            except Exception:
                try:
                    camera.xcamera.play = False
                except Exception:
                    pass
        self.camera_slot.clear_widgets()

    def _on_symbols(self, widget, symbols):
        for symbol in symbols:
            payload = qr_bridge.parse_any_payload(symbol.data)
            if payload is not None:
                self._stop_camera()
                self.handle_payload(payload)
                return
        self.status.text = i18n.tr("QR code non reconnu : ce n'est pas un format LARACRYPT.")
        self.status.color = STATUS_ERROR

    def _start_camera_clicked(self, *_args):
        self.status.text = ""
        self._try_start_camera()

    def _on_gallery_images(self, images, error):
        if error is not None:
            self.status.text = (
                i18n.tr("Échec de lecture de la galerie.")
                + f" ({type(error).__name__}: {error})")
            self.status.color = STATUS_ERROR
            return
        if not images:
            self.status.text = i18n.tr(
                "Aucune image trouvée dans la galerie.")
            self.status.color = STATUS_ERROR
            return
        self._show_gallery_popup(images)

    def _show_gallery_popup(self, images):
        content = BoxLayout(orientation="vertical", spacing=dp(8),
                            padding=dp(8))
        scroll = ScrollView()
        list_box = BoxLayout(orientation="vertical", spacing=dp(6),
                             size_hint_y=None)
        list_box.bind(minimum_height=list_box.setter("height"))
        scroll.add_widget(list_box)
        content.add_widget(scroll)
        popup = Popup(title=i18n.tr("Choisir une image QR"), content=content,
                      size_hint=(0.9, 0.85))
        for uri, name in images:
            button = create_button(name, height=dp(48), font_size=14,
                                   icon="image")
            button.bind(
                on_release=lambda *_b, u=uri: self._on_gallery_uri(u, popup))
            list_box.add_widget(button)
        btn_cancel = create_button("Annuler", icon="close")
        btn_cancel.bind(on_release=popup.dismiss)
        content.add_widget(btn_cancel)
        popup.open()

    def _on_gallery_uri(self, uri, popup):
        popup.dismiss()
        from mobile import android_utils
        try:
            data = android_utils.read_image(uri)
        except Exception as error:
            self.status.text = (
                i18n.tr("Échec de lecture de l'image.")
                + f" ({type(error).__name__}: {error})")
            self.status.color = STATUS_ERROR
            return
        self._on_gallery_bytes(data)

    def _on_gallery_bytes(self, data, error=None):
        if error is not None:
            self.status.text = (
                i18n.tr("Échec de lecture de l'image.")
                + f" ({type(error).__name__}: {error})")
            self.status.color = STATUS_ERROR
            return
        if data is None:
            self.status.text = i18n.tr("Aucune image sélectionnée.")
            self.status.color = STATUS_ERROR
            return
        payload = qr_bridge.decode_image_bytes(data)
        if payload is None:
            self.status.text = i18n.tr(
                "Aucun code QR LARACRYPT détecté dans cette image.")
            self.status.color = STATUS_ERROR
            return
        self.handle_payload(payload)

    def open_filechooser(self, instance):
        from kivy.utils import platform as kivy_platform
        if kivy_platform == "android":
            self._stop_camera()
            from mobile import android_utils
            android_utils.pick_image(self._on_gallery_bytes)
            return
        chooser = FileChooserIconView(filters=["*.png", "*.jpg", "*.jpeg"],
                                      path=os.path.expanduser("~"))
        layout = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        layout.add_widget(chooser)
        btns = BoxLayout(size_hint=(1, None), height=dp(46), spacing=dp(8))
        btn_cancel = create_button("Annuler", icon="close")
        btn_pick = create_button("Choisir cette image", accent=True,
                                 icon="check")
        btns.add_widget(btn_cancel)
        btns.add_widget(btn_pick)
        layout.add_widget(btns)

        popup = Popup(title=i18n.tr("Choisir une image QR"), content=layout,
                      size_hint=(0.9, 0.85))
        btn_cancel.bind(on_release=popup.dismiss)
        btn_pick.bind(on_release=lambda *_: self._pick_file(chooser, popup))
        popup.open()

    def _pick_file(self, chooser, popup):
        selection = chooser.selection
        popup.dismiss()
        if not selection:
            return

        if not qr_bridge.has_decoder():
            self.status.text = i18n.tr("Décodeur QR indisponible : utilisez la saisie manuelle.")
            self.status.color = STATUS_ERROR
            return

        payload = qr_bridge.decode_image_file(selection[0])
        if payload is None:
            self.status.text = (
                i18n.tr("Aucun code QR LARACRYPT détecté dans cette image."))
            self.status.color = STATUS_ERROR
            return

        self.handle_payload(payload)

    def handle_payload(self, payload):
        """Route un QR lu : transfert, partage chiffré ou enrôlement."""
        if self.scan_mode == "transfer":
            if payload.get("type") == "transfer-part":
                receiver = self.manager.get_screen("transfer_import")
                receiver.collect_fragment(payload)
                self.manager.current = "transfer_import"
            else:
                self.status.text = (
                    i18n.tr("QR code non reconnu : un transfert attend des QR "
                    "codes de transfert LARACRYPT."))
                self.status.color = STATUS_ERROR
            return
        if payload.get("type") == "share-enc":
            self._ask_share_password(payload)
            return
        if not payload.get("service") or not isinstance(
                payload.get("keys"), dict):
            self.status.text = (
                i18n.tr("QR code non reconnu : paramètres LARACRYPT manquants."))
            self.status.color = STATUS_ERROR
            return
        preview = self.manager.get_screen("account_import")
        preview.open_payload(payload)
        self.manager.current = "account_import"

    def _ask_share_password(self, blob):
        """Demande le mot de passe de partage puis déchiffre le QR."""
        content = BoxLayout(orientation="vertical", padding=dp(16),
                            spacing=dp(12))
        content.add_widget(create_label(
            "Ce QR code est un partage chiffré.\n"
            "Saisis la clé secrète du compte.", 14, halign="left"))
        input_field = create_input("Clé secrète du compte", password=True)
        content.add_widget(input_field)
        lbl_status = create_status()
        content.add_widget(lbl_status)

        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(48))
        btn_cancel = create_button("Annuler", icon="close")
        btn_ok = create_button("Déchiffrer", accent=True, icon="lock-open-variant")
        btns.add_widget(btn_cancel)
        btns.add_widget(btn_ok)
        content.add_widget(btns)

        popup = Popup(title=i18n.tr("Partage chiffré"), content=content,
                      size_hint=(0.85, 0.5))
        btn_cancel.bind(on_release=popup.dismiss)

        def start_decrypt(_btn):
            password = input_field.text
            if not password:
                lbl_status.text = i18n.tr("La clé secrète est requise.")
                lbl_status.color = STATUS_ERROR
                return
            lbl_status.text = i18n.tr("Déchiffrement…")
            lbl_status.color = theme_colors()["GREY"]
            btn_ok.disabled = True
            App.get_running_app().run_async(
                qr_bridge.decrypt_payload, self._on_share_decrypted,
                blob, password, popup, btn_ok, lbl_status)

        btn_ok.bind(on_release=start_decrypt)
        popup.open()

    def _on_share_decrypted(self, task, popup, btn_ok, lbl_status):
        btn_ok.disabled = False
        if task.error is not None:
            lbl_status.text = friendly_error(
                "Clé secrète incorrecte ou QR code corrompu.", task.error,
                "dechiffrement_partage")
            lbl_status.color = STATUS_ERROR
            return
        popup.dismiss()
        self.status.text = ""
        preview = self.manager.get_screen("account_import")
        preview.open_payload(task.result)
        self.manager.current = "account_import"

# ----------------------------------------------------------------------
# Page 12 : apercu d'un compte avant importation
# ----------------------------------------------------------------------


def _find_duplicate_account(service, identifiant):
    """Renvoie le compte existant identique (service + identifiant), sinon None."""
    app = App.get_running_app()
    service_clean = (service or "").strip().lower()
    ident_clean = (identifiant or "").strip().lower()
    for account in app.db.list_accounts_for_user(app.current_user_id):
        if (account["service"].strip().lower() == service_clean
                and (account["identifiant"] or "").strip().lower()
                == ident_clean):
            return account
    return None


def _return_after_add(manager):
    """Ramène à l'écran depuis lequel l'ajout de compte a été lancé."""
    app = App.get_running_app()
    target = getattr(app, "add_return_to", "vault") or "vault"
    if target == "transfer_export":
        manager.get_screen("transfer_export").refresh_accounts()
    manager.current = target


def _add_back_target():
    """Écran précédent logique depuis le scanner en mode enrôlement."""
    app = App.get_running_app()
    if getattr(app, "add_return_to", "vault") == "transfer_export":
        return "add_choice"
    return "vault"

class ImportPreviewScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pending = None
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: _return_after_add(self.manager))
        header.add_widget(back)
        label = create_label("Aperçu du compte importé", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", spacing=dp(12),
                         size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        scroll.add_widget(body)

        body.add_widget(section_title("Nom du service"))
        self.lbl_service = create_label("", 16, bold=True, halign="left")
        body.add_widget(self.lbl_service)

        body.add_widget(section_title("Identifiant"))
        self.lbl_identifiant = create_label("", 15, color_key="GREY",
                                            halign="left")
        body.add_widget(self.lbl_identifiant)

        body.add_widget(section_title("Algorithme cryptographique"))
        self.badge_row = BoxLayout(size_hint=(1, None), height=dp(30))
        body.add_widget(self.badge_row)

        body.add_widget(section_title("Paramètres publics"))
        self.lbl_params = create_label("", 13, color_key="GREY",
                                       halign="left")
        body.add_widget(self.lbl_params)

        self.lbl_warning = create_label("", 13, color_key="TEXT",
                                        halign="left")
        self.lbl_warning.height = 0
        body.add_widget(self.lbl_warning)

        root.add_widget(scroll)

        self.status = create_status()
        root.add_widget(self.status)

        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(52))
        self.btn_cancel = create_button("Annuler", icon="close")
        self.btn_cancel.bind(on_release=self.on_cancel)
        btns.add_widget(self.btn_cancel)
        self.btn_import = create_button("Importer le compte", accent=True,
                                        icon="check")
        self.btn_import.bind(on_release=self.on_import)
        btns.add_widget(self.btn_import)
        root.add_widget(btns)

        self.add_widget(root)

    def open_payload(self, payload):
        self.pending = payload
        self.status.text = ""
        self.lbl_service.text = payload.get("service", "")
        self.lbl_identifiant.text = i18n.tr("Clé : ••••••")
        algo = payload.get("algo", "RSA")
        self.badge_row.clear_widgets()
        self.badge_row.add_widget(create_badge(algo))
        _set_wrapped(self.lbl_params,
                     _public_params_text(algo, payload.get("keys", {})), 13)

        duplicate = _find_duplicate_account(payload.get("service", ""),
                                            payload.get("identifiant", ""))
        if duplicate is not None:
            self.lbl_warning.text = (
                "Un compte identique existe déjà dans ce coffre "
                f"({duplicate['service']} · {duplicate['identifiant']} · "
                f"{ALGO_LABELS[duplicate['algo']]}). "
                "Supprimez-le d'abord ou choisissez un autre identifiant.")
            self.lbl_warning.color = STATUS_ERROR
            self.lbl_warning.height = dp(int(13 * 1.35) * 4 + 12)
            self.btn_import.disabled = True
        else:
            self.lbl_warning.text = ""
            self.lbl_warning.height = 0
            self.btn_import.disabled = False

    def on_cancel(self, *_args):
        self.pending = None
        _return_after_add(self.manager)

    def on_import(self, *_args):
        if self.pending is None:
            return
        payload = self.pending
        app = App.get_running_app()
        account_id, message = app.db.add_account(
            payload.get("service", ""), payload.get("identifiant", ""),
            payload.get("algo", "RSA"), payload.get("keys", {}),
            user_id=app.current_user_id)
        if account_id is None:
            self.status.text = message
            self.status.color = STATUS_ERROR
            return
        self.pending = None
        self.status.text = (
            f"Compte « {payload.get('service', '')} » importé.")
        self.status.color = STATUS_OK
        Clock.schedule_once(
            lambda *_: _return_after_add(self.manager), 0.6)


# ----------------------------------------------------------------------
# Pages 14 a 19 : transfert hors ligne des comptes par QR codes
# ----------------------------------------------------------------------


class TransferScreen(Screen):
    """Page 14 : choix exporter / importer."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "vault"))
        header.add_widget(back)
        label = create_label("Transférer des comptes", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(create_option_card(
            "share-variant", "Exporter des comptes",
            "Générer un QR code chiffré pour transférer vos comptes "
            "vers un autre appareil.", self._go_export))
        root.add_widget(create_option_card(
            "download", "Importer des comptes",
            "Scanner le QR code d'un ancien appareil pour récupérer "
            "vos comptes.", self._go_import))

        root.add_widget(create_label(
            "Le transfert fonctionne sans Internet : le QR code "
            "chiffré suffit. Le mot de passe ou le code PIN de "
            "l'ancien coffre déchiffre le transfert sur le nouveau "
            "téléphone.",
            13, color_key="GREY", halign="left"))
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(root)

    def _go_export(self, *_args):
        self.manager.get_screen("transfer_export").refresh_accounts()
        self.manager.current = "transfer_export"

    def _go_import(self, *_args):
        self.manager.get_screen("transfer_import").reset_state()
        self.manager.current = "transfer_import"


class _TransferSelectCard(ButtonBehavior, BoxLayout):
    """Carte de sélection : tout le rang est cliquable."""

    def __init__(self, account, **kwargs):
        super().__init__(orientation="horizontal", size_hint=(1, None),
                         height=dp(64), padding=[dp(14), dp(10)],
                         spacing=dp(12))
        self.account = account
        self.selected = True
        self._accent = accent_color()
        self._colors = theme_colors()

        self.icon_holder = BoxLayout(size_hint=(None, 1), width=dp(44))

        def paint_icon(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*self._colors["FIELD"])
                RoundedRectangle(pos=widget.pos, size=widget.size,
                                 radius=[dp(12)])

        self.icon_holder.bind(pos=paint_icon, size=paint_icon)
        self.icon_holder.add_widget(Label(
            text=icons.glyph("account"), font_name=icons.FONT_NAME,
            font_size=sp(22), color=self._accent))
        self.add_widget(self.icon_holder)

        name = account['service']
        self.lbl_name = create_label(name, 15, halign="left")
        self.add_widget(self.lbl_name)

        self.add_widget(create_badge(account['algo']))

        self.lbl_check = Label(text=icons.glyph("checkbox-marked"),
                               font_name=icons.FONT_NAME, font_size=sp(26),
                               color=self._accent, size_hint=(None, 1),
                               width=dp(34))
        self.add_widget(self.lbl_check)

        self.bind(pos=self._paint, size=self._paint)
        self._apply_state()

    def _paint(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            if self.selected:
                Color(self._accent[0], self._accent[1], self._accent[2],
                      0.14)
                RoundedRectangle(pos=self.pos, size=self.size,
                                 radius=[dp(14)])
                Color(*self._accent)
                Line(rounded_rectangle=(self.x, self.y, self.width,
                                        self.height, dp(14)), width=1.4)
            else:
                Color(*self._colors["CARD"])
                RoundedRectangle(pos=self.pos, size=self.size,
                                 radius=[dp(14)])
                Color(*self._colors["BORDER"])
                Line(rounded_rectangle=(self.x, self.y, self.width,
                                        self.height, dp(14)), width=1.0)

    def _apply_state(self):
        if self.selected:
            self.lbl_check.text = icons.glyph("checkbox-marked")
            self.lbl_check.color = self._accent
        else:
            self.lbl_check.text = icons.glyph("checkbox-blank-outline")
            self.lbl_check.color = self._colors["GREY"]
        self._paint()

class TransferExportScreen(Screen):
    """Page 15 : sélection des comptes à exporter."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rows = {}
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "transfer"))
        header.add_widget(back)
        label = create_label("Sélectionner les comptes", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        scroll = ScrollView()
        self.list_box = BoxLayout(orientation="vertical", spacing=dp(8),
                                  size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        root.add_widget(scroll)

        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(48))
        btn_all = create_button("Tout sélectionner", height=48,
                                font_size=14, icon="checkbox-marked")
        btn_all.bind(on_release=lambda *_: self._set_all(True))
        btns.add_widget(btn_all)
        btn_none = create_button("Tout désélectionner", height=48,
                                 font_size=14, icon="checkbox-blank-outline")
        btn_none.bind(on_release=lambda *_: self._set_all(False))
        root.add_widget(btn_none)
        root.add_widget(btns)

        self.lbl_count = create_label("", 13, color_key="GREY")
        root.add_widget(self.lbl_count)

        btn_add = create_button("Ajouter un compte", height=48,
                                font_size=14, icon="plus")
        btn_add.bind(on_release=self._go_add_account)
        root.add_widget(btn_add)

        self.btn_continue = create_button("Continuer", accent=True,
                                          icon="chevron-right")
        self.btn_continue.bind(on_release=self.on_continue)
        root.add_widget(self.btn_continue)

        self.status = create_status()
        root.add_widget(self.status)
        self.add_widget(root)

    def refresh_accounts(self):
        self.list_box.clear_widgets()
        self.rows = {}
        app = App.get_running_app()
        accounts = app.db.list_accounts_for_user(app.current_user_id)
        for account in accounts:
            card = _TransferSelectCard(account)
            card.bind(on_release=self._toggle_row)
            self.list_box.add_widget(card)
            self.rows[account['id']] = (card, account)
        self._update_count()

    def _set_all(self, value):
        for card, _account in self.rows.values():
            card.selected = value
            card._apply_state()
        self._update_count()

    def selected_accounts(self):
        return [account for card, account in self.rows.values()
                if card.selected]

    def _toggle_row(self, card):
        card.selected = not card.selected
        card._apply_state()
        self._update_count()

    def _update_count(self):
        total = len(self.rows)
        selected = len(self.selected_accounts())
        if not total:
            self.lbl_count.text = i18n.tr("Aucun compte enregistré.")
        else:
            self.lbl_count.text = (
                i18n.tr("%d compte(s) sélectionné(s) sur %d")
                % (selected, total))

    def _go_add_account(self, *_args):
        App.get_running_app().add_return_to = "transfer_export"
        self.manager.current = "add_choice"

    def on_continue(self, *_args):
        selected = self.selected_accounts()
        if not selected:
            self.status.text = (
                i18n.tr("Sélectionnez au moins un compte à exporter."))
            self.status.color = STATUS_ERROR
            return
        self.status.text = ""
        self.manager.get_screen("transfer_pwd").prepare(selected)
        self.manager.current = "transfer_pwd"


class TransferIdentityScreen(Screen):
    """Confirmation d'identité avant l'export des comptes (par QR)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._accounts = []
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "transfer_export"))
        header.add_widget(back)
        label = create_label("Confirmer ton identité", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(create_label(
            "Confirme ton mot de passe du coffre ou ton code PIN pour "
            "autoriser l'export des comptes.", 14, color_key="GREY",
            halign="left"))
        root.add_widget(create_label(
            "Ce secret servira aussi à déchiffrer le transfert sur "
            "l'autre téléphone.", 13, color_key="GREY", halign="left"))

        self.pwd_field = create_password_field(
            "Mot de passe du coffre ou code PIN")
        root.add_widget(self.pwd_field["row"])

        self.btn_confirm = create_button("Confirmer et générer le QR",
                                         accent=True, icon="qrcode")
        self.btn_confirm.bind(on_release=self.on_confirm)
        root.add_widget(self.btn_confirm)

        self.status = create_status()
        root.add_widget(self.status)
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(scroll_form(root))

    def prepare(self, accounts):
        self._accounts = accounts
        self.pwd_field["input"].text = ""
        self.status.text = ""

    def on_confirm(self, *_args):
        app = App.get_running_app()
        value = self.pwd_field["input"].text
        if not value:
            self.status.text = i18n.tr("La confirmation est requise.")
            self.status.color = STATUS_ERROR
            return
        user = app.get_current_user()
        ok_pin = app.db.check_security("pin", value)
        ok_password = False
        if user:
            ok_password = app.db.verify_login(user["email"], value)[0]
        if not (ok_pin or ok_password):
            self.status.text = i18n.tr("Identité non confirmée.")
            self.status.color = STATUS_ERROR
            self.pwd_field["input"].text = ""
            return
        self.btn_confirm.disabled = True
        self.status.text = i18n.tr("Génération du QR code…")
        self.status.color = theme_colors()["GREY"]
        App.get_running_app().run_async(
            qr_transfer.create_transfer, self._on_transfer_created,
            self._accounts, value)

    def _on_transfer_created(self, task):
        self.btn_confirm.disabled = False
        if task.error is not None:
            self.status.text = (
                friendly_error(
                    "La génération du transfert a échoué. Réessaie.",
                    task.error, "generation_transfert")
                + f" ({type(task.error).__name__}: {task.error})")
            self.status.color = STATUS_ERROR
            return
        tid, fragments = task.result
        self.status.text = ""
        self.pwd_field["input"].text = ""
        self.manager.get_screen("transfer_show").open_fragments(
            tid, fragments)
        self.manager.current = "transfer_show"



class TransferShowScreen(Screen):
    """Page 17 : affichage du QR code de transfert unique."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tid = None
        self.fragments = []
        self.index = 0
        self.dir_path = None
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "transfer"))
        header.add_widget(back)
        label = create_label("Transfert sécurisé", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        self.lbl_progress = create_label("", 16, bold=True)
        root.add_widget(self.lbl_progress)

        self.qr_image = Image(size_hint=(1, 1), allow_stretch=True)
        root.add_widget(self.qr_image)

        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(48))
        self.btn_prev = create_button("Précédent", height=48, font_size=14,
                                      icon="chevron-left")
        self.btn_prev.bind(on_release=lambda *_: self._move(-1))
        btns.add_widget(self.btn_prev)
        self.btn_next = create_button("Suivant", height=48, font_size=14,
                                      icon="chevron-right")
        self.btn_next.bind(on_release=lambda *_: self._move(1))
        btns.add_widget(self.btn_next)
        root.add_widget(btns)

        self.btn_done = create_button("Terminer", accent=True, icon="check")
        self.btn_done.bind(on_release=self.on_done)
        root.add_widget(self.btn_done)

        self.status = create_status()
        root.add_widget(self.status)
        self.add_widget(root)

    def open_fragments(self, tid, fragments):
        self.tid = tid
        self.fragments = fragments
        self.index = 0
        if not fragments:
            self.status.text = i18n.tr("Aucun QR code à générer.")
            self.status.color = STATUS_ERROR
            return
        app = App.get_running_app()
        self.dir_path = os.path.join(app.user_data_dir, "qr_transferts",
                                     "transfert_" + tid)
        os.makedirs(self.dir_path, exist_ok=True)
        try:
            for fragment in fragments:
                qr_bridge.encode_payload_png(
                    fragment, os.path.join(
                        self.dir_path,
                        "transfert_%s_%d.png"
                        % (tid, fragment["seq"] + 1)),
                    high_capacity=True)
        except Exception as error:
            try:
                from kivy.logger import Logger
                Logger.exception("Génération QR transfert: %s", error)
            except Exception:
                pass
            if type(error).__name__ == "DataOverflowError":
                self.status.text = i18n.tr(
                    "Trop de comptes pour un QR unique. "
                    "Sélectionnez moins de comptes.")
            else:
                self.status.text = (
                    i18n.tr("Échec de génération du QR code.")
                    + f" ({type(error).__name__}: {error})")
            self.status.color = STATUS_ERROR
            return
        self.status.text = (
            i18n.tr("Images enregistrées dans : ") + self.dir_path)
        self.status.color = STATUS_OK
        self._show()

    def _show(self):
        total = len(self.fragments)
        fragment = self.fragments[self.index]
        self.qr_image.source = os.path.join(
            self.dir_path,
            "transfert_%s_%d.png" % (self.tid, fragment["seq"] + 1))
        self.qr_image.reload()
        if total == 1:
            self.lbl_progress.text = i18n.tr(
                "Code QR unique pour ce transfert.")
            self.btn_prev.disabled = True
            self.btn_prev.opacity = 0
            self.btn_next.disabled = True
            self.btn_next.opacity = 0
            return

        self.lbl_progress.text = (
            f"Transfert {self.tid} : code {self.index + 1} sur {total}")
        self.btn_prev.disabled = self.index == 0
        self.btn_prev.opacity = 0 if self.index == 0 else 1
        self.btn_next.disabled = self.index == total - 1
        self.btn_next.opacity = 0 if self.index == total - 1 else 1

    def _move(self, delta):
        new_index = self.index + delta
        if 0 <= new_index < len(self.fragments):
            self.index = new_index
            self._show()

    def on_done(self, *_args):
        self.manager.current = "vault"


class TransferImportScreen(Screen):
    """Import d'un transfert : scan du QR puis dechiffrement."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tid = None
        self.total = None
        self.collected = {}
        self._auto_scan = False
        self._gallery_import = False
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "transfer"))
        header.add_widget(back)
        label = create_label("Importer un transfert", 18, bold=True,
                             halign="left")
        header.add_widget(label)
        root.add_widget(header)

        self.lbl_progress = create_label(
            "Scannez le QR code de transfert présenté par l'ancien "
            "téléphone.", 14, color_key="GREY", halign="left")
        root.add_widget(self.lbl_progress)

        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(48))
        btn_scan = create_button("Importer le code QR", height=48, font_size=14,
                                 icon="qrcode")
        btn_scan.bind(on_release=self._go_scan)
        btns.add_widget(btn_scan)
        btn_gallery = create_button("Importer une image du code QR",
                                    height=48, font_size=14,
                                    icon="image-multiple")
        btn_gallery.bind(on_release=self._go_gallery)
        btns.add_widget(btn_gallery)
        root.add_widget(btns)

        self.pwd_field = create_password_field(
            "Mot de passe ou code PIN de l'ancien coffre")
        self.pwd_field["row"].height = 0
        root.add_widget(self.pwd_field["row"])

        self.btn_decrypt = create_button("Déchiffrer le transfert",
                                         accent=True,
                                         icon="lock-open-variant")
        self.btn_decrypt.height = 0
        self.btn_decrypt.size_hint_y = None
        self.btn_decrypt.bind(on_release=self.on_decrypt)
        self.btn_decrypt.disabled = True
        self.btn_decrypt.opacity = 0
        root.add_widget(self.btn_decrypt)

        self.status = create_status()
        root.add_widget(self.status)
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(scroll_form(root))

    def on_pre_enter(self, *args):
        # Clic sur « Importer des comptes » : scan direct du QR code.
        if self._auto_scan:
            self._auto_scan = False
            Clock.schedule_once(lambda *_: self._go_scan(), 0.4)

    def reset_state(self):
        self.tid = None
        self.total = None
        self.collected = {}
        self._auto_scan = True
        self._gallery_import = False
        self.status.text = ""
        self.pwd_field["input"].text = ""
        self.pwd_field["row"].height = 0
        self.btn_decrypt.height = 0
        self.btn_decrypt.disabled = True
        self.btn_decrypt.opacity = 0
        self.lbl_progress.text = i18n.tr(
            "Scannez le QR code de transfert présenté par l'ancien "
            "téléphone.")
        self.lbl_progress.color = theme_colors()["GREY"]

    def _go_scan(self, *_args):
        self._gallery_import = False
        scanner = self.manager.get_screen("scanner")
        scanner.auto_import = False
        scanner.scan_mode = "transfer"
        self.manager.current = "scanner"

    def _go_gallery(self, *_args):
        self._gallery_import = True
        scanner = self.manager.get_screen("scanner")
        scanner.auto_import = True
        scanner.scan_mode = "transfer"
        self.manager.current = "scanner"

    def collect_fragment(self, fragment):
        tid = fragment.get("tid")
        total = fragment.get("total")
        seq = fragment.get("seq")
        if (not isinstance(tid, str) or not tid
                or not isinstance(total, int) or isinstance(total, bool)
                or total < 1
                or not isinstance(seq, int) or isinstance(seq, bool)
                or seq < 0 or seq >= total):
            self.status.text = i18n.tr("Fragment de transfert invalide.")
            self.status.color = STATUS_ERROR
            return
        if self.tid is not None and (tid != self.tid or total != self.total):
            self.status.text = (
                i18n.tr("Deux transferts différents ont été mélangés : "
                "recommencez depuis le début."))
            self.status.color = STATUS_ERROR
            return
        if self.tid is None:
            self.tid = tid
            self.total = total
        self.collected[seq] = fragment
        auto_next = not self._gallery_import
        self._gallery_import = False
        self.status.text = ""
        received = len(self.collected)
        if received < self.total:
            missing = [str(i + 1) for i in range(self.total)
                       if i not in self.collected]
            self.lbl_progress.text = (
                f"Transfert {self.tid} : {received} / {self.total} "
                f"fragments reçus. Manquants : {', '.join(missing)}.")
            if auto_next:
                Clock.schedule_once(lambda *_: self._go_scan(), 0.6)
        else:
            self.lbl_progress.text = i18n.tr(
                "Transfert reçu. Saisis le mot de passe ou "
                "le code PIN pour déchiffrer.")
            self.lbl_progress.color = STATUS_OK
            self.pwd_field["row"].height = dp(52)
            self.btn_decrypt.opacity = 1
            self.btn_decrypt.disabled = False
            self.btn_decrypt.height = dp(52)

    def on_decrypt(self, *_args):
        password = self.pwd_field["input"].text
        if not password:
            self.status.text = i18n.tr(
                "Le mot de passe ou code PIN est requis.")
            self.status.color = STATUS_ERROR
            return
        self.btn_decrypt.disabled = True
        self.status.text = i18n.tr("Déchiffrement du transfert…")
        self.status.color = theme_colors()["GREY"]

        def worker(fragments, pwd):
            blob = qr_transfer.assemble_fragments(fragments)
            return qr_transfer.decrypt_transfer(blob, pwd)

        App.get_running_app().run_async(
            worker, self._on_decrypted, list(self.collected.values()),
            password)

    def _on_decrypted(self, task):
        if task.error is not None:
            self.btn_decrypt.disabled = False
            self.status.text = friendly_error(
                "Déchiffrement impossible : mot de passe incorrect ou "
                "données corrompues.", task.error, "dechiffrement_transfert")
            self.status.color = STATUS_ERROR
            return
        payload = task.result
        self.reset_state()
        confirm = self.manager.get_screen("transfer_confirm")
        confirm.open_accounts(payload["accounts"])
        self.manager.current = "transfer_confirm"



class TransferConfirmScreen(Screen):
    """Page 19 : liste des comptes recus, conflits, importation."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._accounts = []
        self._imported = False
        root = BoxLayout(orientation="vertical", padding=dp(24),
                         spacing=dp(12))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                             icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "transfer"))
        header.add_widget(back)
        label = create_label("Comptes prêts à être importés", 18,
                             bold=True, halign="left")
        header.add_widget(label)
        root.add_widget(header)

        scroll = ScrollView()
        self.list_box = BoxLayout(orientation="vertical", spacing=dp(8),
                                  size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        root.add_widget(scroll)

        self.status = create_status()
        root.add_widget(self.status)

        btns = BoxLayout(spacing=dp(10), size_hint=(1, None), height=dp(52))
        self.btn_cancel = create_button("Annuler", icon="close")
        self.btn_cancel.bind(on_release=lambda *_: setattr(
            self.manager, "current", "vault"))
        btns.add_widget(self.btn_cancel)
        self.btn_import = create_button("Importer les comptes",
                                        accent=True, icon="download")
        self.btn_import.bind(on_release=self.on_import)
        btns.add_widget(self.btn_import)
        root.add_widget(btns)

        self.add_widget(root)

    def open_accounts(self, accounts):
        self._accounts = accounts
        self._imported = False
        self.status.text = ""
        self.btn_import.opacity = 1
        self.btn_import.disabled = False
        self.btn_import.height = dp(52)
        self.btn_cancel.label_text.text = i18n.tr("Annuler")
        self.list_box.clear_widgets()
        for account in accounts:
            row = BoxLayout(size_hint=(1, None), height=dp(48),
                            spacing=dp(10))
            row.add_widget(create_badge(account.get("algo", "RSA")))
            duplicate = _find_duplicate_account(
                account.get("service", ""),
                account.get("identifiant", ""))
            text = (f"{account.get('service', '')} · "
                    f"{i18n.tr('Clé : ••••••')}")
            if duplicate is not None:
                text += "  (déjà présent, sera ignoré)"
            name = create_label(text, 14, halign="left")
            if duplicate is not None:
                name.color = STATUS_ERROR
            row.add_widget(name)
            self.list_box.add_widget(row)

    def on_import(self, *_args):
        if self._imported:
            self.manager.current = "vault"
            return
        app = App.get_running_app()
        added = 0
        for account in self._accounts:
            if _find_duplicate_account(account.get("service", ""),
                                       account.get("identifiant", "")):
                continue
            account_id, message = app.db.add_account(
                account.get("service", ""),
                account.get("identifiant", ""),
                account.get("algo", "RSA"), account.get("keys", {}),
                user_id=app.current_user_id)
            if account_id is not None:
                added += 1
        self._imported = True
        self.status.text = (
            f"Vos comptes ont été importés avec succès "
            f"({added} nouveau(x)).")
        self.status.color = STATUS_OK
        self.btn_import.opacity = 0
        self.btn_import.height = 0
        self.btn_cancel.label_text.text = i18n.tr("Retour à l'accueil")


# ----------------------------------------------------------------------
# Module 4 - ServerVerifier : simulateur de service distant
# ----------------------------------------------------------------------

REASON_LABELS = {
    "OK": "OK",
    "CODE_MISMATCH": "Code incorrect",
    "EXPIRED": "Code expiré",
    "INVALID_PROOF": "Preuve invalide",
    "INVALID_PARAMS": "Paramètres incorrects",
    "INVALID_KEYS": "Clé invalide",
    "REPLAYED": "Code déjà utilisé",
}


class VerifierScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pending_payload = None

        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10),
                         size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14, icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current", "vault"))
        header.add_widget(back)
        label = create_label("Vérificateur cryptographique", 18,
                             bold=True, halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(create_label(
            "Testez la validation des codes générés par les moteurs "
            "cryptographiques de LARACRYPT. Simulation locale : "
            "aucun serveur distant.", 13, color_key="GREY",
            halign="left"))

        root.add_widget(section_title("Enrôlement d'un service simulé"))
        self.field_service = create_input("Nom du service (ex : ENSPM)", height=46)
        self.field_identifiant = create_input("Identifiant du compte", height=46)
        self.spinner_algo = Spinner(
            text="RSA", values=("RSA", "ElGamal", "Merkle-Hellman (Sac à dos)"),
            size_hint=(1, None), height=dp(46), font_size=sp(15))
        root.add_widget(self.field_service)
        root.add_widget(self.field_identifiant)
        root.add_widget(self.spinner_algo)

        self.btn_enroll = create_button("Générer le QR d'enrôlement",
                                        accent=True, icon="qrcode")
        self.btn_enroll.bind(on_release=self.on_enroll)
        root.add_widget(self.btn_enroll)

        self.status_enroll = create_status()
        root.add_widget(self.status_enroll)

        self.qr_slot = BoxLayout(size_hint=(1, None), height=dp(0))
        root.add_widget(self.qr_slot)

        self.btn_push = create_button(
            "Ajouter ce compte au coffre (simulation de scan)",
            icon="plus")
        self.btn_push.bind(on_release=self.on_push_to_vault)
        root.add_widget(self.btn_push)

        root.add_widget(section_title("Vérification d'un code"))
        self.spinner_account = Spinner(text=i18n.tr("Aucun compte enrôlé"), values=(),
                                       size_hint=(1, None), height=dp(46),
                                       font_size=sp(14))
        root.add_widget(self.spinner_account)

        self.lbl_current = create_label("", 13, color_key="GREY",
                                        halign="left")
        root.add_widget(self.lbl_current)

        self.field_code = create_input("Code à 6 chiffres", height=46)
        root.add_widget(self.field_code)

        self.btn_verify = create_button("Vérifier le code", accent=True,
                                        icon="check")
        self.btn_verify.bind(on_release=self.on_verify)
        root.add_widget(self.btn_verify)

        btns = BoxLayout(size_hint=(1, None), height=dp(48), spacing=dp(10))
        self.btn_expired = create_button("Tester un code expiré",
                                         icon="timer")
        self.btn_expired.bind(on_release=self.on_test_expired)
        self.btn_scenarios = create_button("Scénarios de test",
                                           icon="test-tube")
        self.btn_scenarios.bind(on_release=self.on_run_scenarios)
        btns.add_widget(self.btn_expired)
        btns.add_widget(self.btn_scenarios)
        root.add_widget(btns)

        result_row = BoxLayout(size_hint=(1, None), height=dp(48),
                               spacing=dp(8))
        self.glyph_result = Label(text="", font_name=icons.FONT_NAME,
                                  font_size=sp(26), size_hint=(None, 1))
        self.glyph_result.width = dp(36)
        result_row.add_widget(self.glyph_result)
        self.lbl_result = create_label("", 17, bold=True, halign="left")
        result_row.add_widget(self.lbl_result)
        root.add_widget(result_row)
        self.lbl_detail = create_label("", 13, color_key="GREY")
        root.add_widget(self.lbl_detail)

        scroll_root.add_widget(root)
        self.add_widget(scroll_root)

    def on_pre_enter(self, *args):
        self.refresh_accounts()

    def refresh_accounts(self):
        app = App.get_running_app()
        accounts = app.db.list_accounts_for_user(app.current_user_id)
        labels = [self._account_label(a) for a in accounts]
        self.spinner_account.values = labels
        self.spinner_account.text = labels[0] if labels else i18n.tr("Aucun compte enrôlé")
        self.lbl_current.text = self._current_code_text()

    def _current_code_text(self):
        """Code affiché actuellement pour le compte sélectionné."""
        account = self._selected_account()
        if account is None:
            return ""
        try:
            submission = otp_engine.generate_otp(
                account["algo"], account["keys"],
                t=otp_engine.time_counter())
        except (ValueError, KeyError):
            return "Paramètres du compte invalides."
        code = submission["otp"]
        return f"Code actuel : {code[:3]} {code[3:]}"

    @staticmethod
    def _account_label(account):
        # Cle secrete jamais affichee ; l'identifiant interne rend le
        # libelle unique dans la liste de selection.
        return (f"{account['service']} · {ALGO_LABELS[account['algo']]}"
                f" · #{account['id']}")

    def _selected_account(self):
        app = App.get_running_app()
        accounts = app.db.list_accounts_for_user(app.current_user_id)
        for account in accounts:
            if self._account_label(account) == self.spinner_account.text:
                return account
        return None

    @staticmethod
    def _algo_from_spinner(text):
        if text.startswith("RSA"):
            return "RSA"
        if text.startswith("ElGamal"):
            return "ELGAMAL"
        return "KNAPSACK"

    # --- Enrôlement (génération de clés + QR) -------------------------

    def on_enroll(self, instance):
        service = self.field_service.text.strip()
        if not service:
            self.status_enroll.text = i18n.tr("Le nom du service est requis.")
            self.status_enroll.color = STATUS_ERROR
            return

        algo = self._algo_from_spinner(self.spinner_algo.text)
        identifiant = self.field_identifiant.text.strip()
        self.status_enroll.text = f"Génération des clés {ALGO_LABELS[algo]}…"
        self.status_enroll.color = theme_colors()["GREY"]
        self.btn_enroll.disabled = True
        App.get_running_app().run_async(self._enroll_worker, self._on_enroll_done,
                                        (service, identifiant, algo))

    @staticmethod
    def _enroll_worker(args):
        service, identifiant, algo = args
        keys = otp_engine.generate_keys(algo)
        return qr_bridge.build_enrollment_payload(service, identifiant, algo, keys)

    def _on_enroll_done(self, task):
        self.btn_enroll.disabled = False
        if task.error is not None:
            self.status_enroll.text = friendly_error("L'enrôlement a échoué. Réessaie.", task.error, "enrolement")
            self.status_enroll.color = STATUS_ERROR
            return

        payload = task.result
        qr_dir = os.path.join(App.get_running_app().user_data_dir, "qr")
        os.makedirs(qr_dir, exist_ok=True)
        filename = f"enrolement_{qr_bridge.safe_filename(payload['service'])}.png"
        qr_path = os.path.join(qr_dir, filename)

        try:
            qr_bridge.encode_payload_png(payload, qr_path)
        except Exception as error:
            self.status_enroll.text = (
                f"QR indisponible ({error}). Utilisez la saisie manuelle.")
            self.status_enroll.color = STATUS_ERROR
            return

        self.pending_payload = payload
        self.qr_slot.clear_widgets()
        self.qr_slot.height = dp(230)
        self.qr_slot.add_widget(AsyncImage(source=qr_path, size_hint=(1, 1),
                                           fit_mode="contain"))
        self.status_enroll.text = f"QR généré : {filename}"
        self.status_enroll.color = STATUS_OK

    def on_push_to_vault(self, instance):
        if self.pending_payload is None:
            self.status_enroll.text = i18n.tr("Générez d'abord un QR d'enrôlement.")
            self.status_enroll.color = STATUS_ERROR
            return

        payload = self.pending_payload
        app = App.get_running_app()
        account_id, message = app.db.add_account(
            payload["service"], payload.get("identifiant", ""),
            payload["algo"], payload["keys"],
            user_id=app.current_user_id)
        if account_id:
            self.status_enroll.text = f"« {payload['service']} » ajouté au coffre."
            self.status_enroll.color = STATUS_OK
            self.qr_slot.clear_widgets()
            self.qr_slot.height = dp(0)
            self.pending_payload = None
            self.refresh_accounts()
        else:
            self.status_enroll.text = message
            self.status_enroll.color = STATUS_ERROR

    # --- Vérification (voie indépendante : contrôle de la preuve) -----

    def on_verify(self, instance):
        self._verify_current()

    def on_test_expired(self, instance):
        account = self._selected_account()
        if account is None:
            self._show_result(False, i18n.tr("Aucun compte enrôlé."), 0.0)
            return
        t_old = otp_engine.time_counter() - 3
        submission = otp_engine.generate_otp(account["algo"],
                                             account["keys"], t=t_old)
        self.field_code.text = submission["otp"]
        verdict = otp_verifier.verify_proof(
            account["algo"], account["keys"], submission["proof"],
            submission["otp"], t_old, t_server=otp_engine.time_counter())
        self._show_verdict(verdict)

    def _verify_current(self):
        account = self._selected_account()
        if account is None:
            self._show_result(False, i18n.tr("Aucun compte enrôlé."), 0.0)
            return
        try:
            t_now = otp_engine.time_counter()
            # Le « client » soumet son code accompagné de sa preuve ;
            # le vérificateur contrôle la preuve par la voie publique
            # (signature ou déchiffrement), sans régénérer le code.
            submission = otp_engine.generate_otp(account["algo"],
                                                 account["keys"], t=t_now)
            verdict = otp_verifier.verify_proof(
                account["algo"], account["keys"], submission["proof"],
                self.field_code.text.strip(), t_now,
                t_server=otp_engine.time_counter())
        except ValueError as error:
            self._show_result(
                False, i18n.tr("Clés invalides : ") + str(error), 0.0)
            return
        self._show_verdict(verdict)

    def on_run_scenarios(self, instance):
        account = self._selected_account()
        if account is None:
            self.lbl_result.text = i18n.tr("Scénarios indisponibles")
            self.lbl_result.color = STATUS_ERROR
            self.lbl_detail.text = i18n.tr("Aucun compte enrôlé.")
            return

        algo = account["algo"]
        keys = account["keys"]
        t_now = otp_engine.time_counter()
        lines = []

        def record(name, verdict):
            issue = (i18n.tr("valide") if verdict["valid"]
                     else i18n.tr("refusé"))
            reason = i18n.tr(REASON_LABELS.get(verdict["reason"],
                                               verdict["reason"]))
            lines.append(f"{name} : {reason} ({issue}, "
                         f"{verdict['elapsed_ms']:.2f} ms)")

        # 1. Code correct
        good = otp_engine.generate_otp(algo, keys, t=t_now)
        record(i18n.tr("Code correct"),
               otp_verifier.verify_proof(algo, keys, good["proof"],
                                         good["otp"], t_now, t_server=t_now))
        # 2. Code incorrect
        wrong = "000000" if good["otp"] != "000000" else "000001"
        record(i18n.tr("Code incorrect"),
               otp_verifier.verify_proof(algo, keys, good["proof"], wrong,
                                         t_now, t_server=t_now))
        # 3. Code expiré (t-3)
        old = otp_engine.generate_otp(algo, keys, t=t_now - 3)
        record(i18n.tr("Code expiré"),
               otp_verifier.verify_proof(algo, keys, old["proof"],
                                         old["otp"], t_now - 3,
                                         t_server=t_now))
        # 4. Preuve altérée
        proof = good["proof"]
        if algo == "ELGAMAL":
            bad_proof = (proof[0] + 1, proof[1])
        else:
            bad_proof = proof + 1
        record(i18n.tr("Preuve altérée"),
               otp_verifier.verify_proof(algo, keys, bad_proof,
                                         good["otp"], t_now,
                                         t_server=t_now))
        # 5. Clé invalide
        broken = dict(keys)
        if algo == "RSA":
            broken["d"] = 3
        elif algo == "ELGAMAL":
            broken["y"] = (broken["y"] + 1) % broken["p"]
        else:
            broken["q"] = 4
        record(i18n.tr("Clé invalide"),
               otp_verifier.verify_proof(algo, broken, good["proof"],
                                         good["otp"], t_now,
                                         t_server=t_now))
        # 6. Compte inexistant (aucune clé disponible)
        record(i18n.tr("Compte inexistant"),
               otp_verifier.verify_proof(algo, {}, good["proof"],
                                         good["otp"], t_now,
                                         t_server=t_now))
        # 7. Code déjà utilisé (anti-rejeu)
        record(i18n.tr("Code déjà utilisé"),
               otp_verifier.verify_proof(algo, keys, good["proof"],
                                         good["otp"], t_now,
                                         t_server=t_now,
                                         used_counters={t_now}))

        self.lbl_result.text = i18n.tr("Scénarios exécutés")
        self.lbl_result.color = STATUS_OK
        self.lbl_detail.text = "\n".join(lines)

    def _show_verdict(self, verdict):
        valid = verdict["valid"]
        self.glyph_result.text = icons.glyph(
            "check-circle" if valid else "close")
        self.glyph_result.color = STATUS_OK if valid else STATUS_ERROR
        self.lbl_result.text = i18n.tr(
            "Authentification réussie" if valid
            else REASON_LABELS.get(verdict["reason"], "Vérification échouée"))
        self.lbl_result.color = STATUS_OK if valid else STATUS_ERROR
        drift = verdict["counter"] - otp_engine.time_counter()
        drift_text = {0: "t", -1: "t-1", 1: "t+1"}.get(drift, f"{drift:+d}")
        algo = ALGO_LABELS.get(verdict["algo"], verdict["algo"])
        code_submitted = self.field_code.text.strip() or "-"
        self.lbl_detail.text = (
            f"{i18n.tr('Code soumis : ')}{code_submitted} · {algo} · "
            f"{i18n.tr('fenêtre ')}{drift_text} (t={verdict['counter']}) · "
            f"{verdict['remaining_sec']} {i18n.tr('s restantes')} · "
            f"{i18n.tr('vérification en')} {verdict['elapsed_ms']:.2f} ms\n"
            f"{verdict['detail']}")

    def _show_result(self, valid, detail, elapsed_ms):
        self.glyph_result.text = icons.glyph(
            "check-circle" if valid else "close")
        self.glyph_result.color = STATUS_OK if valid else STATUS_ERROR
        self.lbl_result.text = i18n.tr(
            "Authentification réussie" if valid
            else "Authentification échouée")
        self.lbl_result.color = STATUS_OK if valid else STATUS_ERROR
        self.lbl_detail.text = detail


# ----------------------------------------------------------------------
# Module 5 - BenchAlgorithms : comparaison des temps d'exécution
# ----------------------------------------------------------------------

class BenchBar(BoxLayout):
    """Ligne de mesure : étiquette, barre dorée proportionnelle, valeur."""

    def __init__(self, label_text, value_text, fraction, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(30)
        self.spacing = dp(8)

        label = create_label(label_text, 13, color_key="GREY",
                             halign="left")
        label.size_hint_x = None
        label.width = dp(160)
        self.add_widget(label)

        bar_widget = Widget(size_hint=(1, 1))

        def paint(widget, *args):
            widget.canvas.clear()
            with widget.canvas:
                Color(0.55, 0.53, 0.48, 0.22)
                RoundedRectangle(pos=widget.pos, size=widget.size,
                                 radius=[dp(6)])
                Color(*accent_color())
                RoundedRectangle(
                    pos=widget.pos,
                    size=(widget.width * max(0.02,
                          min(1.0, fraction)), widget.height),
                    radius=[dp(6)])

        bar_widget.bind(pos=paint, size=paint)
        self.add_widget(bar_widget)

        value = create_label(value_text, 13, bold=True)
        value.size_hint_x = None
        value.width = dp(92)
        self.add_widget(value)


class AlgorithmsScreen(Screen):
    """Comparaison mesurée des trois algorithmes cryptographiques."""

    ALGO_NOTES = {
        "RSA": "Signature du compteur - référence actuelle.",
        "ELGAMAL": "Signature à aléa déterministe - log. discret.",
        "KNAPSACK": "Somme de sous-ensemble, usage pédagogique.",
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(20),
                         spacing=dp(10), size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        header = BoxLayout(size_hint=(1, None), height=dp(52),
                           spacing=dp(8))
        back = create_button("Retour", height=48, font_size=14,
                      icon="arrow-left")
        back.size_hint_x = None
        back.width = dp(110)
        back.bind(on_release=lambda *_: setattr(self.manager, "current",
                                                "vault"))
        header.add_widget(back)
        label = create_label("Algorithmes & temps", 18, bold=True,
                             halign="left")
        label.size_hint_x = 1
        header.add_widget(label)
        root.add_widget(header)

        root.add_widget(section_title("Les trois moteurs de LARACRYPT"))
        colors = theme_colors()
        for algo in ("RSA", "ELGAMAL", "KNAPSACK"):
            row = BoxLayout(size_hint=(1, None), height=dp(30),
                            spacing=dp(10))
            glyph_label = Label(text=icons.glyph(icons.algorithm_icon(algo)),
                                font_name=icons.FONT_NAME,
                                font_size=sp(18), color=accent_color(),
                                size_hint=(None, 1), width=dp(28))
            row.add_widget(glyph_label)
            name = create_label(ALGO_LABELS[algo], 14, bold=True,
                                halign="left")
            name.size_hint_x = None
            name.width = dp(130)
            row.add_widget(name)
            note = create_label(self.ALGO_NOTES[algo], 12,
                                color_key="GREY", halign="left")
            note.size_hint_x = 1
            row.add_widget(note)
            root.add_widget(row)

        root.add_widget(section_title("Comparaison mesurée"))
        self.btn_run = create_button("Lancer la comparaison",
                                     accent=True, icon="speedometer")
        self.btn_run.bind(on_release=self.on_run)
        root.add_widget(self.btn_run)

        self.status = create_status()
        root.add_widget(self.status)

        self.results_box = BoxLayout(orientation="vertical",
                                     size_hint_y=None, spacing=dp(6))
        self.results_box.bind(
            minimum_height=self.results_box.setter("height"))
        root.add_widget(self.results_box)

        root.add_widget(create_label(
            "Mesures moyennes sur plusieurs fenêtres de 30 s ; les temps"
            " varient selon l'appareil. La génération des clés ElGamal"
            " (premier sûr) peut prendre plusieurs secondes.",
            12, color_key="GREY", halign="left"))

        scroll_root.add_widget(root)
        self.add_widget(scroll_root)

    def on_pre_enter(self, *args):
        self.results_box.clear_widgets()
        self.status.text = ""

    def on_run(self, instance):
        self.btn_run.disabled = True
        self.status.text = (i18n.tr("Mesure en cours… (la génération des clés "
                            "ElGamal peut prendre plusieurs secondes)"))
        self.status.color = theme_colors()["GREY"]
        self.results_box.clear_widgets()
        App.get_running_app().run_async(benchmark.run_all,
                                        self._on_results, 8)

    def _on_results(self, task):
        self.btn_run.disabled = False
        if task.error is not None:
            self.status.text = friendly_error("La comparaison a échoué. Réessaie.", task.error, "benchmark")
            self.status.color = STATUS_ERROR
            return

        results = task.result
        iterations = results[0]["iterations"] if results else 0
        self.status.text = (f"Temps moyens mesurés sur "
                            f"{iterations} fenêtres de 30 s")
        self.status.color = STATUS_OK

        maxima = {key: max(row[key] for row in results)
                  for key in ("keygen_ms", "gen_avg_ms", "verify_avg_ms")}

        self.results_box.clear_widgets()
        for row in results:
            algo = row["algo"]
            header = BoxLayout(size_hint=(1, None), height=dp(28),
                               spacing=dp(8))
            glyph_label = Label(
                text=icons.glyph(icons.algorithm_icon(algo)),
                font_name=icons.FONT_NAME, font_size=sp(16),
                color=accent_color(), size_hint=(None, 1),
                width=dp(24))
            header.add_widget(glyph_label)
            name = create_label(
                f"{ALGO_LABELS[algo]} - clés {row['keygen_ms']:.1f} ms",
                14, bold=True, halign="left")
            name.size_hint_x = 1
            header.add_widget(name)
            self.results_box.add_widget(header)

            self.results_box.add_widget(BenchBar(
                "Génération du code",
                f"{row['gen_avg_ms']:.2f} ms",
                row["gen_avg_ms"] / maxima["gen_avg_ms"]))
            self.results_box.add_widget(BenchBar(
                "Vérification indépendante",
                f"{row['verify_avg_ms']:.2f} ms",
                row["verify_avg_ms"] / maxima["verify_avg_ms"]))
            self.results_box.add_widget(BenchBar(
                "Génération des clés",
                f"{row['keygen_ms']:.1f} ms",
                row["keygen_ms"] / maxima["keygen_ms"]))
            self.results_box.add_widget(Label(size_hint=(1, None),
                                              height=dp(10)))


def settings_row(icon_name, title, subtitle, on_release):
    """Ligne de paramètres : carte cliquable avec icône, titre, description."""
    colors = theme_colors()

    btn = Button(size_hint=(1, None), height=dp(68),
                 background_normal="", background_down="",
                 background_color=(0, 0, 0, 0))

    def paint(widget, *args):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*colors["CARD"])
            RoundedRectangle(pos=widget.pos, size=widget.size,
                             radius=[dp(14)])

    btn.bind(pos=paint, size=paint)

    row = BoxLayout(spacing=dp(12), padding=dp(12))
    glyph_label = Label(text=icons.glyph(icon_name),
                        font_name=icons.FONT_NAME, font_size=sp(26),
                        color=accent_color(), size_hint=(None, 1))
    glyph_label.width = dp(40)
    row.add_widget(glyph_label)
    column = BoxLayout(orientation="vertical", spacing=dp(2))
    t = create_label(title, 15, bold=True, halign="left")
    d = create_label(subtitle, 12, color_key="GREY", halign="left")
    column.add_widget(t)
    column.add_widget(d)
    row.add_widget(column)

    content = AnchorLayout()
    content.add_widget(row)
    btn.add_widget(content)
    content.size = btn.size
    content.pos = btn.pos
    btn.bind(pos=content.setter("pos"), size=content.setter("size"))
    btn.bind(on_release=on_release)
    btn.title_label = t
    btn.subtitle_label = d
    return btn


def settings_header(screen, title, back_target):
    """En-tête commun des pages de paramètres : Retour + titre."""
    header = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(8))
    back = create_button("Retour", height=48, font_size=14,
                         icon="arrow-left")
    back.size_hint_x = None
    back.width = dp(110)
    back.bind(on_release=lambda *_: setattr(screen.manager, "current",
                                            back_target))
    header.add_widget(back)
    label = create_label(title, 18, bold=True, halign="left")
    label.size_hint_x = 1
    header.add_widget(label)
    return header


class SettingsScreen(Screen):
    """Page 24 : paramètres généraux, organisés par catégories."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10),
                         size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        root.add_widget(settings_header(self, "Paramètres", "vault"))

        root.add_widget(section_title("Apparence"))
        self.row_theme = settings_row(
            "theme-light-dark", "Thème clair / sombre",
            "Choisissez le thème, changement immédiat",
            lambda *_: setattr(self.manager, "current", "theme"))
        root.add_widget(self.row_theme)
        self.row_language = settings_row(
            "translate", "Langue", "",
            lambda *_: setattr(self.manager, "current", "language"))
        root.add_widget(self.row_language)

        root.add_widget(section_title("Sécurité"))
        self.row_security = settings_row(
            "shield-lock-outline", "Sécurité",
            "Mot de passe, PIN, biométrie, verrouillage automatique",
            lambda *_: setattr(self.manager, "current", "security"))
        root.add_widget(self.row_security)

        root.add_widget(section_title("Comptes"))
        self.row_backup = settings_row(
            "backup-restore", "Sauvegarde et restauration",
            "Fichier local chiffré par mot de passe",
            lambda *_: setattr(self.manager, "current", "backup"))
        root.add_widget(self.row_backup)

        root.add_widget(section_title("Informations"))
        self.row_algorithms = settings_row(
            "speedometer", "Comparer les algorithmes",
            "Temps de génération et de vérification",
            lambda *_: setattr(self.manager, "current", "algorithms"))
        root.add_widget(self.row_algorithms)
        self.row_about = settings_row(
            "information", "À propos de LARACRYPT",
            "Version et description du projet",
            lambda *_: setattr(self.manager, "current", "about"))
        root.add_widget(self.row_about)

        root.add_widget(Label(size_hint=(1, 1)))
        root.add_widget(create_label("Version 1.0", 12, color_key="GREY"))
        scroll_root.add_widget(root)
        self.add_widget(scroll_root)

    def on_pre_enter(self, *_):
        self.row_language.subtitle_label.text = (
            "Français" if i18n.get_language() == "fr" else "English")


class ThemePreview(BoxLayout):
    """Mini-maquette colorée d'un thème (page 25)."""

    def __init__(self, mode, **kwargs):
        super().__init__(**kwargs)
        theme = THEMES[mode]
        with self.canvas:
            Color(*theme["BACKGROUND"])
            self.bg = RoundedRectangle(pos=self.pos, size=self.size,
                                       radius=[dp(8)])
            Color(*theme["CARD"])
            self.card = RoundedRectangle(radius=[dp(4)])
            Color(*theme["TEXT"])
            self.text_line = RoundedRectangle(radius=[dp(2)])
        self.bind(pos=self._repaint, size=self._repaint)
        self._repaint()

    def _repaint(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size
        self.card.pos = (self.x + dp(8), self.y + dp(20))
        self.card.size = (self.width - dp(16), dp(28))
        self.text_line.pos = (self.x + dp(14), self.y + dp(32))
        self.text_line.size = (dp(60), dp(4))


class ThemeScreen(Screen):
    """Page 25 : choix du thème clair / sombre, changement immédiat."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))

        root.add_widget(settings_header(self, "Apparence", "settings"))

        self.card_clair = self._make_card("clair", "Clair")
        self.card_sombre = self._make_card("sombre", "Sombre")
        root.add_widget(self.card_clair)
        root.add_widget(self.card_sombre)
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(root)

    def _make_card(self, mode, title):
        colors = theme_colors()
        btn = Button(size_hint=(1, None), height=dp(150),
                     background_normal="", background_down="",
                     background_color=(0, 0, 0, 0))

        def paint(widget, *args):
            widget.canvas.before.clear()
            with widget.canvas.before:
                Color(*colors["CARD"])
                RoundedRectangle(pos=widget.pos, size=widget.size,
                                 radius=[dp(14)])

        btn.bind(pos=paint, size=paint)

        column = BoxLayout(orientation="vertical", spacing=dp(8),
                           padding=dp(12))
        column.add_widget(ThemePreview(mode, size_hint=(1, None),
                                       height=dp(70)))
        row = BoxLayout(spacing=dp(8))
        row.add_widget(create_label(title, 16, bold=True, halign="left"))
        row.add_widget(Label(size_hint=(1, 1)))
        check = Label(text="", font_name=icons.FONT_NAME, font_size=sp(24),
                      color=accent_color(), size_hint=(None, 1))
        check.width = dp(36)
        row.add_widget(check)
        btn.check = check
        column.add_widget(row)

        content = AnchorLayout()
        content.add_widget(column)
        btn.add_widget(content)
        content.size = btn.size
        content.pos = btn.pos
        btn.bind(pos=content.setter("pos"), size=content.setter("size"))
        btn.bind(on_release=lambda *_: self.select_mode(mode))
        return btn

    def select_mode(self, mode):
        if mode == _current_theme["mode"]:
            self.refresh_selection()
            return
        app = App.get_running_app()
        app.save_settings({"mode": mode})
        app.rebuild_interface()
        # rebuild_interface a recrée les écrans : passer par app.sm,
        # l'ancien écran n'a plus de manager.
        screen = app.sm.get_screen("theme")
        screen.refresh_selection()
        app.sm.current = "theme"

    def refresh_selection(self):
        mode = _current_theme["mode"]
        for card, card_mode in ((self.card_clair, "clair"),
                                (self.card_sombre, "sombre")):
            card.check.text = icons.glyph(
                "checkbox-marked" if card_mode == mode
                else "checkbox-blank-outline")

    def on_pre_enter(self, *_):
        self.refresh_selection()


class AboutScreen(Screen):
    """Page 29 : à propos de LARACRYPT."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12),
                         size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        root.add_widget(settings_header(self, "À propos", "settings"))
        root.add_widget(Label(size_hint=(1, None), height=dp(12)))
        root.add_widget(logo_image(90))
        root.add_widget(create_label("LARACRYPT", 22, bold=True))
        self.lbl_version = create_label("Version 1.0", 14, color_key="GREY")
        root.add_widget(self.lbl_version)
        root.add_widget(create_label(
            "LARACRYPT est une application expérimentale "
            "d'authentification cryptographique intégrant RSA, ElGamal et "
            "Merkle-Hellman. Elle permet la génération et la vérification "
            "locale de codes d'authentification dans une architecture "
            "fonctionnant hors connexion.", 14, color_key="GREY",
            halign="left"))
        self.row_algorithms = settings_row(
            "speedometer", "Informations sur les algorithmes",
            "RSA, ElGamal et Merkle-Hellman",
            lambda *_: setattr(self.manager, "current", "algorithms"))
        root.add_widget(self.row_algorithms)
        root.add_widget(Label(size_hint=(1, 1)))
        scroll_root.add_widget(root)
        self.add_widget(scroll_root)


def pref_flag(app, key):
    """Lit un booléen de préférence (accepte 1/0, true/false, oui/non...)."""
    value = app.db.get_pref(key, "0")
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def friendly_error(message_key, error, label):
    """Message compréhensible pour l'utilisateur (page 31).

    Seule la classe de l'exception est écrite dans le journal local :
    aucune trace technique brute ni secret n'est affiché à l'écran.
    """
    try:
        app = App.get_running_app()
        os.makedirs(app.user_data_dir, exist_ok=True)
        with open(os.path.join(app.user_data_dir, "laracrypt_errors.log"),
                  "a", encoding="utf-8") as handle:
            handle.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {label}: "
                         f"{type(error).__name__}\n")
    except Exception:
        pass
    return i18n.tr(message_key)


def copy_with_clear_guard(code):
    """Copie un code ; efface le presse-papiers après 30 s si l'option
    d'effacement automatique est activée dans les paramètres."""
    Clipboard.copy(code)
    app = App.get_running_app()
    if not pref_flag(app, "clear_clipboard"):
        return

    def clear(_dt):
        if Clipboard.paste() == code:
            Clipboard.copy("")

    Clock.schedule_once(clear, 30)


class SecurityScreen(Screen):
    """Page 27 : paramètres de sécurité du coffre local."""

    AUTO_LOCK_OPTIONS = [("0", "Jamais"), ("1", "1 minute"),
                         ("5", "5 minutes"), ("15", "15 minutes")]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10))

        root.add_widget(settings_header(self, "Sécurité", "settings"))

        root.add_widget(section_title("Coffre local"))
        self.row_password = settings_row(
            "lock", "Modifier le mot de passe",
            "Protéger l'accès au coffre",
            lambda *_: setattr(self.manager, "current",
                               "security_password"))
        root.add_widget(self.row_password)
        self.row_pin = settings_row(
            "numeric", "Modifier le code PIN", "Déverrouillage rapide",
            lambda *_: setattr(self.manager, "current", "security_pin"))
        root.add_widget(self.row_pin)

        root.add_widget(section_title("Accès et confidentialité"))
        self.row_biometric = settings_row(
            "fingerprint", "Biométrie", "",
            lambda *_: self.toggle_biometric())
        root.add_widget(self.row_biometric)
        self.row_autolock = settings_row(
            "timer", "Verrouillage automatique", "",
            lambda *_: self.cycle_autolock())
        root.add_widget(self.row_autolock)
        self.row_clipboard = settings_row(
            "content-copy", "Effacer le presse-papiers", "",
            lambda *_: self.toggle_clipboard())
        root.add_widget(self.row_clipboard)

        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(root)

    def on_pre_enter(self, *_):
        app = App.get_running_app()
        bio = pref_flag(app, "biometric")
        self.row_biometric.subtitle_label.text = i18n.tr(
            "Activée" if bio else "Désactivée")
        minutes = app.db.get_pref("auto_lock_minutes", "0")
        labels = dict(self.AUTO_LOCK_OPTIONS)
        label = labels.get(minutes, "Jamais")
        self.row_autolock.subtitle_label.text = i18n.tr(
            f"{label} · touchez pour changer")
        clip = pref_flag(app, "clear_clipboard")
        self.row_clipboard.subtitle_label.text = i18n.tr(
            "Activé · effacement après 30 s" if clip else "Désactivé")

    def toggle_biometric(self):
        app = App.get_running_app()
        app.save_settings({"biometric": "0" if pref_flag(app, "biometric")
                           else "1"})
        self.on_pre_enter()

    def cycle_autolock(self):
        app = App.get_running_app()
        keys = [key for key, _label in self.AUTO_LOCK_OPTIONS]
        current = app.db.get_pref("auto_lock_minutes", "0")
        index = keys.index(current) if current in keys else 0
        following = keys[(index + 1) % len(keys)]
        app.save_settings({"auto_lock_minutes": following})
        self.on_pre_enter()

    def toggle_clipboard(self):
        app = App.get_running_app()
        app.save_settings({"clear_clipboard": "0" if pref_flag(
            app, "clear_clipboard") else "1"})
        self.on_pre_enter()


class SecurityPasswordScreen(Screen):
    """Modification du mot de passe du coffre (AuthLock)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))

        root.add_widget(settings_header(self, "Mot de passe du coffre",
                                        "security"))
        self.field_current = create_password_field("Mot de passe actuel")
        self.field_new = create_password_field("Nouveau mot de passe")
        self.field_confirm = create_password_field("Confirmer le nouveau mot de passe")
        root.add_widget(self.field_current["row"])
        root.add_widget(self.field_new["row"])
        root.add_widget(self.field_confirm["row"])
        self.status = create_status()
        root.add_widget(self.status)
        btn = create_button("Enregistrer le mot de passe", accent=True,
                            icon="content-save")
        btn.bind(on_release=self.on_submit)
        root.add_widget(btn)
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(scroll_form(root))

    def on_submit(self, instance):
        current = self.field_current["input"].text
        new = self.field_new["input"].text
        confirm = self.field_confirm["input"].text
        if new != confirm:
            self.status.text = (
                i18n.tr("Les nouveaux mots de passe ne correspondent pas."))
            self.status.color = STATUS_ERROR
            return
        ok, message = App.get_running_app().db.change_password(current, new)
        self.status.text = message
        self.status.color = STATUS_OK if ok else STATUS_ERROR
        if ok:
            Clock.schedule_once(
                lambda *_: setattr(App.get_running_app().sm, "current",
                                   "security"), 1.2)


class SecurityPinScreen(Screen):
    """Modification du code PIN (4 ou 6 chiffres), stocké haché."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))

        root.add_widget(settings_header(self, "Code PIN", "security"))
        self.field_current = create_password_field("PIN actuel")
        self.field_new = create_password_field("Nouveau PIN (4 ou 6 chiffres)")
        self.field_confirm = create_password_field("Confirmer le nouveau PIN")
        root.add_widget(self.field_current["row"])
        root.add_widget(self.field_new["row"])
        root.add_widget(self.field_confirm["row"])
        self.status = create_status()
        root.add_widget(self.status)
        btn = create_button("Enregistrer le PIN", accent=True,
                            icon="content-save")
        btn.bind(on_release=self.on_submit)
        root.add_widget(btn)
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(scroll_form(root))

    def on_submit(self, instance):
        db = App.get_running_app().db
        current = self.field_current["input"].text
        new = self.field_new["input"].text
        confirm = self.field_confirm["input"].text
        if db.has_security("pin") and not db.check_security("pin", current):
            self.status.text = i18n.tr("PIN actuel incorrect.")
            self.status.color = STATUS_ERROR
            return
        if len(new) not in (4, 6) or not new.isdigit():
            self.status.text = i18n.tr("Le PIN doit contenir 4 ou 6 chiffres.")
            self.status.color = STATUS_ERROR
            return
        if new != confirm:
            self.status.text = i18n.tr("Les PIN ne correspondent pas.")
            self.status.color = STATUS_ERROR
            return
        db.set_security("pin", new)
        self.status.text = i18n.tr("PIN modifié avec succès.")
        self.status.color = STATUS_OK
        Clock.schedule_once(
            lambda *_: setattr(App.get_running_app().sm, "current",
                                   "security"), 1.2)


class BackupScreen(Screen):
    """Page 28 : sauvegarde et restauration locales chiffrées."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10))

        root.add_widget(settings_header(self, "Sauvegarde locale", "settings"))
        self.row_create = settings_row(
            "content-save", "Créer une sauvegarde",
            "Exportez vos comptes dans un fichier chiffré",
            lambda *_: setattr(self.manager, "current", "backup_create"))
        root.add_widget(self.row_create)
        self.row_restore = settings_row(
            "backup-restore", "Restaurer une sauvegarde",
            "Récupérez vos comptes depuis un fichier existant",
            lambda *_: setattr(self.manager, "current", "backup_restore"))
        root.add_widget(self.row_restore)
        root.add_widget(create_label(
            "La sauvegarde chiffre vos comptes et vos préférences avec "
            "votre mot de passe. Elle ne contient pas le mot de passe du "
            "coffre : chaque téléphone garde le sien.", 13,
            color_key="GREY", halign="left"))
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(root)


class BackupCreateScreen(Screen):
    """Page 28 : création d'une sauvegarde locale chiffrée."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10),
                         size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        root.add_widget(settings_header(self, "Créer une sauvegarde",
                                        "backup"))
        root.add_widget(create_label(
            "Le fichier contiendra vos comptes et vos préférences, "
            "chiffrés avec votre mot de passe. Le mot de passe du coffre "
            "n'est pas inclus.", 13, color_key="GREY", halign="left"))
        self.field_password = create_password_field(
            "Mot de passe de sauvegarde")
        self.field_confirm = create_password_field(
            "Confirmer le mot de passe")
        root.add_widget(self.field_password["row"])
        root.add_widget(self.field_confirm["row"])
        root.add_widget(create_label("Emplacement du fichier :", 13,
                                     color_key="GREY", halign="left"))
        self.field_path = create_input(self._default_path(), height=46)
        root.add_widget(self.field_path)
        self.status = create_status()
        root.add_widget(self.status)
        btn = create_button("Chiffrer et enregistrer", accent=True,
                            icon="content-save")
        btn.bind(on_release=self.on_submit)
        root.add_widget(btn)
        scroll_root.add_widget(root)
        self.add_widget(scroll_root)

    @staticmethod
    def _default_path():
        app = App.get_running_app()
        folder = os.path.join(app.user_data_dir, "backups")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        return os.path.join(folder, f"laracrypt-{stamp}.larabackup")

    def on_submit(self, instance):
        password = self.field_password["input"].text
        confirm = self.field_confirm["input"].text
        if len(password) < 4:
            self.status.text = (
                i18n.tr("Le mot de passe doit contenir au moins 4 caractères."))
            self.status.color = STATUS_ERROR
            return
        if password != confirm:
            self.status.text = i18n.tr("Les mots de passe ne correspondent pas.")
            self.status.color = STATUS_ERROR
            return
        path = self.field_path.text.strip()
        if not path:
            self.status.text = i18n.tr("Choisissez un emplacement pour le fichier.")
            self.status.color = STATUS_ERROR
            return
        db = App.get_running_app().db
        accounts = [
            {"service": a["service"], "identifiant": a["identifiant"],
             "algo": a["algo"], "keys": a["keys"],
             "created_at": a.get("created_at")}
            for a in db.list_accounts_for_user(
                App.get_running_app().current_user_id)
        ]
        try:
            blob = backup_lib.create_backup(accounts, db.list_prefs(),
                                            password)
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            backup_lib.write_backup(path, blob)
        except (ValueError, OSError) as error:
            self.status.text = str(error)
            self.status.color = STATUS_ERROR
            return
        self.status.text = i18n.tr("Sauvegarde chiffrée enregistrée : ") + path
        self.status.color = STATUS_OK
        self.field_password["input"].text = ""
        self.field_confirm["input"].text = ""


class BackupRestoreScreen(Screen):
    """Page 28 : restauration d'une sauvegarde chiffrée."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._payload = None
        self._plan = None

        scroll_root = ScrollView()
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(10),
                         size_hint_y=None)
        root.bind(minimum_height=root.setter("height"))

        root.add_widget(settings_header(self, "Restaurer une sauvegarde",
                                        "backup"))
        root.add_widget(create_label("Fichier de sauvegarde :", 13,
                                     color_key="GREY", halign="left"))
        self.field_path = create_input(
            "Chemin du fichier .larabackup", height=46)
        root.add_widget(self.field_path)
        btn_browse = create_button("Parcourir les fichiers", icon="download")
        btn_browse.bind(on_release=self.open_filechooser)
        root.add_widget(btn_browse)
        self.field_password = create_password_field(
            "Mot de passe de sauvegarde")
        root.add_widget(self.field_password["row"])
        btn_verify = create_button("Déchiffrer et vérifier", accent=True,
                                   icon="shield-check")
        btn_verify.bind(on_release=self.on_verify)
        root.add_widget(btn_verify)
        self.status = create_status()
        root.add_widget(self.status)
        self.preview_box = BoxLayout(orientation="vertical",
                                     size_hint_y=None, spacing=dp(6))
        self.preview_box.bind(
            minimum_height=self.preview_box.setter("height"))
        root.add_widget(self.preview_box)
        self.btn_import = create_button("Importer les comptes", accent=True,
                                        icon="download")
        self.btn_import.disabled = True
        self.btn_import.bind(on_release=self.on_import)
        root.add_widget(self.btn_import)
        scroll_root.add_widget(root)
        self.add_widget(scroll_root)

    def open_filechooser(self, instance):
        chooser = FileChooserIconView(filters=["*.larabackup", "*.json"],
                                      path=os.path.expanduser("~"))
        layout = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        layout.add_widget(chooser)
        btns = BoxLayout(size_hint=(1, None), height=dp(46), spacing=dp(8))
        btn_cancel = create_button("Annuler", icon="close")
        btn_pick = create_button("Choisir ce fichier", accent=True,
                                 icon="check")
        btns.add_widget(btn_cancel)
        btns.add_widget(btn_pick)
        layout.add_widget(btns)
        popup = Popup(title=i18n.tr("Choisir une sauvegarde"), content=layout,
                      size_hint=(0.9, 0.85))
        btn_cancel.bind(on_release=popup.dismiss)
        btn_pick.bind(on_release=lambda *_: self._pick_file(chooser, popup))
        popup.open()

    def _pick_file(self, chooser, popup):
        selection = chooser.selection
        popup.dismiss()
        if selection:
            self.field_path.text = selection[0]

    def on_verify(self, instance):
        self._payload = None
        self._plan = None
        self.btn_import.disabled = True
        self.preview_box.clear_widgets()
        path = self.field_path.text.strip()
        password = self.field_password["input"].text
        try:
            blob = backup_lib.read_backup(path)
            payload = backup_lib.open_backup(blob, password)
        except ValueError as error:
            self.status.text = str(error)
            self.status.color = STATUS_ERROR
            return
        self._payload = payload
        to_import, duplicates = backup_lib.plan_restore(
            App.get_running_app().db, payload["accounts"])
        self._plan = (to_import, duplicates)
        self.preview_box.add_widget(create_label(
            f"{len(payload['accounts'])} compte(s) dans la sauvegarde : "
            f"{len(to_import)} à importer, "
            f"{len(duplicates)} doublon(s) ignoré(s).", 14, halign="left"))
        for account in to_import:
            self.preview_box.add_widget(create_label(
                f"• {account['service']} · "
                f"{i18n.tr('Clé : ••••••')} · "
                f"{ALGO_LABELS.get(account['algo'], account['algo'])}",
                13, color_key="GREY", halign="left"))
        self.status.text = i18n.tr("Sauvegarde vérifiée et authentique.")
        self.status.color = STATUS_OK
        self.btn_import.disabled = False

    def on_import(self, instance):
        if self._payload is None or self._plan is None:
            return
        to_import, duplicates = self._plan
        db = App.get_running_app().db
        imported = 0
        for account in to_import:
            account_id, _message = db.add_account(
                account["service"], account.get("identifiant", ""),
                account["algo"], account["keys"],
                user_id=App.get_running_app().current_user_id)
            if account_id:
                imported += 1
        for key, value in self._payload["prefs"].items():
            db.set_pref(key, str(value))
        app = App.get_running_app()
        app._load_settings()
        app._apply_window_theme()
        self.status.text = (f"{imported} compte(s) importé(s), "
                            f"{len(duplicates)} doublon(s) ignoré(s).")
        self.status.color = STATUS_OK
        self._payload = None
        self._plan = None
        self.btn_import.disabled = True
        self.preview_box.clear_widgets()
        self.field_password["input"].text = ""


class LanguageScreen(Screen):
    """Page 26 : choix de la langue, changement immédiat."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))

        root.add_widget(settings_header(self, "Langue", "settings"))
        root.add_widget(create_label(
            "Langue de l'application. Le changement est immédiat et "
            "conservé.", 13, color_key="GREY", halign="left"))

        self.card_fr = settings_row(
            "check-circle", "Français", "",
            lambda *_: self.select_language("fr"))
        self.card_en = settings_row(
            "check-circle", "English", "",
            lambda *_: self.select_language("en"))
        root.add_widget(self.card_fr)
        root.add_widget(self.card_en)
        root.add_widget(Label(size_hint=(1, 1)))
        self.add_widget(root)

    def select_language(self, code):
        app = App.get_running_app()
        if i18n.get_language() != code:
            app.set_language(code)
        # rebuild_interface a recrée les écrans : passer par app.sm.
        screen = app.sm.get_screen("language")
        screen.refresh_selection()
        app.sm.current = "language"

    def refresh_selection(self):
        current = i18n.get_language()
        for card, card_code in ((self.card_fr, "fr"), (self.card_en, "en")):
            card.subtitle_label.text = i18n.tr(
                "Sélectionnée" if card_code == current
                else "Appuyer pour choisir")

    def on_pre_enter(self, *_):
        self.refresh_selection()


# ----------------------------------------------------------------------
# Application
# ----------------------------------------------------------------------

class LARACRYPTApp(App):
    title = "LARACRYPT"

    def build(self):
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.db = AppDatabase(os.path.join(self.user_data_dir, "laracrypt.db"))
        self.add_return_to = "vault"
        self._load_settings()
        self._apply_window_theme()

        self.sm = ScreenManager()
        self.sm.add_widget(WelcomeScreen(name="welcome"))
        self.sm.add_widget(FeaturesScreen(name="features"))
        self.sm.add_widget(RegisterScreen(name="register"))
        self.sm.add_widget(AddUserScreen(name="add_user"))
        self.sm.add_widget(PinScreen(name="pin"))
        self.sm.add_widget(BiometricScreen(name="biometric"))
        self.sm.add_widget(DoneScreen(name="done"))
        self.sm.add_widget(LoginScreen(name="login"))
        self.sm.add_widget(VaultScreen(name="vault"))
        self.sm.add_widget(AddAccountScreen(name="add_account"))
        self.sm.add_widget(AddChoiceScreen(name="add_choice"))
        self.sm.add_widget(AccountDetailsScreen(name="account_details"))
        self.sm.add_widget(ShareQRScreen(name="account_share"))
        self.sm.add_widget(ScannerScreen(name="scanner"))
        self.sm.add_widget(ImportPreviewScreen(name="account_import"))
        self.sm.add_widget(TransferScreen(name="transfer"))
        self.sm.add_widget(TransferExportScreen(name="transfer_export"))
        self.sm.add_widget(TransferIdentityScreen(name="transfer_pwd"))
        self.sm.add_widget(TransferShowScreen(name="transfer_show"))
        self.sm.add_widget(TransferImportScreen(name="transfer_import"))
        self.sm.add_widget(TransferConfirmScreen(name="transfer_confirm"))
        self.sm.add_widget(VerifierScreen(name="verifier"))
        self.sm.add_widget(AlgorithmsScreen(name="algorithms"))
        self.sm.add_widget(SettingsScreen(name="settings"))
        self.sm.add_widget(ThemeScreen(name="theme"))
        self.sm.add_widget(LanguageScreen(name="language"))
        self.sm.add_widget(AboutScreen(name="about"))
        self.sm.add_widget(SecurityScreen(name="security"))
        self.sm.add_widget(SecurityPasswordScreen(
            name="security_password"))
        self.sm.add_widget(SecurityPinScreen(name="security_pin"))
        self.sm.add_widget(BackupScreen(name="backup"))
        self.sm.add_widget(BackupCreateScreen(name="backup_create"))
        self.sm.add_widget(BackupRestoreScreen(name="backup_restore"))
        self.sm.current = "welcome"

        return self.sm

    def enter_vault(self):
        self.sm.current = "vault"

    # --- Profils utilisateurs -------------------------------------
    def get_current_user(self):
        """Profil actif ; None = mode invité. Initialisé paresseusement."""
        if not hasattr(self, "_current_user"):
            self._current_user = False
        if self._current_user is False:
            self._current_user = None
            raw = self.db.get_pref("current_user_id")
            if raw and raw != "none":
                try:
                    self._current_user = self.db.get_user(int(raw))
                except (TypeError, ValueError):
                    self._current_user = None
            if self._current_user is None and raw is None:
                users = self.db.list_users()
                if users:
                    self._current_user = users[0]
        return self._current_user or None

    @property
    def current_user_id(self):
        user = self.get_current_user()
        return user["id"] if user else None

    def set_current_user(self, user):
        self._current_user = user
        self.db.set_pref("current_user_id",
                         str(user["id"]) if user else "none")

    def switch_user(self, user):
        """Change de profil et recharge l'interface sur le coffre."""
        self.set_current_user(user)
        self.rebuild_interface()
        self.sm.current = "vault"

    # --- Apparence -----------------------------------------------------

    def _settings_file(self):
        return os.path.join(self.user_data_dir, "settings.json")

    def _load_settings(self):
        mode = self.db.get_pref("mode")
        if mode not in THEMES:
            # Compatibilité avec l'ancien fichier settings.json.
            try:
                with open(self._settings_file(), "r", encoding="utf-8") as handle:
                    mode = json.load(handle).get("mode", "clair")
            except Exception:
                mode = "clair"
        _current_theme["mode"] = mode if mode in THEMES else "clair"
        i18n.set_language(self.db.get_pref("lang", "fr"))

    def save_settings(self, patch):
        data = {"mode": _current_theme["mode"]}
        data.update(patch)
        if "mode" in patch and patch["mode"] in THEMES:
            _current_theme["mode"] = patch["mode"]
            data["mode"] = patch["mode"]
        for key, value in data.items():
            try:
                self.db.set_pref(key, str(value))
            except Exception:
                pass
        try:
            with open(self._settings_file(), "w", encoding="utf-8") as handle:
                json.dump(data, handle)
        except Exception:
            pass

    def set_language(self, code):
        """Change la langue, la conserve et rebuild l'interface."""
        i18n.set_language(code)
        self.save_settings({"lang": i18n.get_language()})
        self.rebuild_interface()

    def _apply_window_theme(self):
        try:
            Window.clearcolor = theme_colors()["BACKGROUND"]
        except Exception:
            pass

    def rebuild_interface(self):
        current = self.sm.current
        self.sm.clear_widgets()
        self._apply_window_theme()
        self.sm.add_widget(WelcomeScreen(name="welcome"))
        self.sm.add_widget(FeaturesScreen(name="features"))
        self.sm.add_widget(RegisterScreen(name="register"))
        self.sm.add_widget(AddUserScreen(name="add_user"))
        self.sm.add_widget(PinScreen(name="pin"))
        self.sm.add_widget(BiometricScreen(name="biometric"))
        self.sm.add_widget(DoneScreen(name="done"))
        self.sm.add_widget(LoginScreen(name="login"))
        self.sm.add_widget(VaultScreen(name="vault"))
        self.sm.add_widget(AddAccountScreen(name="add_account"))
        self.sm.add_widget(AddChoiceScreen(name="add_choice"))
        self.sm.add_widget(AccountDetailsScreen(name="account_details"))
        self.sm.add_widget(ShareQRScreen(name="account_share"))
        self.sm.add_widget(ScannerScreen(name="scanner"))
        self.sm.add_widget(ImportPreviewScreen(name="account_import"))
        self.sm.add_widget(TransferScreen(name="transfer"))
        self.sm.add_widget(TransferExportScreen(name="transfer_export"))
        self.sm.add_widget(TransferIdentityScreen(name="transfer_pwd"))
        self.sm.add_widget(TransferShowScreen(name="transfer_show"))
        self.sm.add_widget(TransferImportScreen(name="transfer_import"))
        self.sm.add_widget(TransferConfirmScreen(name="transfer_confirm"))
        self.sm.add_widget(VerifierScreen(name="verifier"))
        self.sm.add_widget(AlgorithmsScreen(name="algorithms"))
        self.sm.add_widget(SettingsScreen(name="settings"))
        self.sm.add_widget(ThemeScreen(name="theme"))
        self.sm.add_widget(LanguageScreen(name="language"))
        self.sm.add_widget(AboutScreen(name="about"))
        self.sm.add_widget(SecurityScreen(name="security"))
        self.sm.add_widget(SecurityPasswordScreen(
            name="security_password"))
        self.sm.add_widget(SecurityPinScreen(name="security_pin"))
        self.sm.add_widget(BackupScreen(name="backup"))
        self.sm.add_widget(BackupCreateScreen(name="backup_create"))
        self.sm.add_widget(BackupRestoreScreen(name="backup_restore"))
        self.sm.current = current if self.sm.has_screen(current) else "welcome"

    # --- Threads ---------------------------------------------------------

    def run_async(self, function, callback, *args):
        """Exécute function(*args) hors du thread UI, puis callback(task)."""
        task = Task()

        def worker():
            try:
                task.result = function(*args)
            except Exception as error:  # propagé à l'UI via task.error
                task.error = error
                try:
                    from kivy.logger import Logger
                    Logger.exception("Erreur asynchrone: %s", error)
                except Exception:
                    pass
            Clock.schedule_once(lambda dt: callback(task), 0)

        self.executor.submit(worker)


if __name__ == "__main__":
    LARACRYPTApp().run()
