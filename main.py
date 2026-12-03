from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.metrics import dp


# Identité visuelle LARACRYPT
BLACK = (0.025, 0.025, 0.03, 1)
GOLD = (0.83, 0.65, 0.25, 1)
WHITE = (1, 1, 1, 1)


class HomeScreen(BoxLayout):

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=[dp(25), dp(35), dp(25), dp(35)],
            spacing=dp(20),
            **kwargs
        )

        # Logo
        self.logo = Image(
            source="mobile/assets/logo_laracrypt.jpg",
            size_hint=(1, 0.55),
            fit_mode="contain"
        )
        self.add_widget(self.logo)

        # Nom de l'application
        self.title = Label(
            text="[b]LARACRYPT[/b]",
            markup=True,
            font_size="32sp",
            color=GOLD,
            size_hint=(1, 0.12)
        )
        self.add_widget(self.title)

        # Description
        self.description = Label(
            text="La sécurité numérique, repensée.",
            font_size="15sp",
            color=WHITE,
            size_hint=(1, 0.10)
        )
        self.add_widget(self.description)

        # Espace flexible
        self.add_widget(BoxLayout())

        # Bouton Commencer
        self.start_button = Button(
            text="[b]COMMENCER[/b]",
            markup=True,
            font_size="17sp",
            color=BLACK,
            background_normal="",
            background_color=GOLD,
            size_hint=(1, None),
            height=dp(55)
        )

        self.start_button.bind(on_release=self.start_app)
        self.add_widget(self.start_button)

        # Signature
        self.footer = Label(
            text="LARACRYPT, DIGITAL SECURITY",
            font_size="10sp",
            color=(0.65, 0.65, 0.65, 1),
            size_hint=(1, 0.10)
        )
        self.add_widget(self.footer)

    def start_app(self, instance):
        print("Bienvenue dans LARACRYPT !")


class LARACRYPTApp(App):

    def build(self):
        Window.clearcolor = BLACK
        Window.size = (400, 750)

        self.title = "LARACRYPT"

        return HomeScreen()


if __name__ == "__main__":
    LARACRYPTApp().run()