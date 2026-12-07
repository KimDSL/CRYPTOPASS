import os
import requests
from dotenv import load_dotenv


load_dotenv()

API_URL = os.getenv(
    "LARACRYPT_API_URL",
    "http://127.0.0.1:8000"
)


class ApiService:

    def __init__(self):
        self.base_url = API_URL.rstrip("/")
        self.timeout = 10

    def register(self, username, email, password):
        try:
            response = requests.post(
                f"{self.base_url}/register",
                json={
                    "username": username,
                    "email": email,
                    "password": password
                },
                timeout=self.timeout
            )

            try:
                data = response.json()
            except ValueError:
                data = {}

            if response.status_code == 201:
                return True, data

            return False, data.get(
                "detail",
                "Erreur lors de la création du compte."
            )

        except requests.exceptions.ConnectionError:
            return False, "Serveur inaccessible. Vérifiez la connexion."

        except requests.exceptions.Timeout:
            return False, "Le serveur ne répond pas assez rapidement."

        except requests.exceptions.RequestException:
            return False, "Erreur de communication avec le serveur."

    def login(self, identifier, password):
        try:
            response = requests.post(
                f"{self.base_url}/login",
                json={
                    "identifier": identifier,
                    "password": password
                },
                timeout=self.timeout
            )

            try:
                data = response.json()
            except ValueError:
                data = {}

            if response.status_code == 200:
                return True, data

            if response.status_code == 429:
                return False, ("Trop de tentatives de connexion. \n Veuillez patienter 3 minutes avant de réessayer.")

            return False, data.get(
                "detail",
                "Identifiant ou mot de passe incorrect."
            )

        except requests.exceptions.ConnectionError:
            return False, "Serveur inaccessible. Vérifiez la connexion."

        except requests.exceptions.Timeout:
            return False, "Le serveur ne répond pas assez rapidement."

        except requests.exceptions.RequestException:
            return False, "Erreur de communication avec le serveur."

    def get_profile(self, token):
        try:
            response = requests.get(
                f"{self.base_url}/me",
                headers={
                    "Authorization": f"Bearer {token}"
                },
                timeout=self.timeout
            )

            try:
                data = response.json()
            except ValueError:
                data = {}

            if response.status_code == 200:
                return True, data

            if response.status_code == 401:
                return False, "Session expirée ou jeton invalide."

            if response.status_code == 403:
                return False, "Votre compte est désactivé."

            return False, data.get(
                "detail",
                "Impossible de récupérer votre profil."
            )

        except requests.exceptions.ConnectionError:
            return False, "Serveur inaccessible. Vérifiez la connexion."

        except requests.exceptions.Timeout:
            return False, "Le serveur ne répond pas assez rapidement."

        except requests.exceptions.RequestException:
            return False, "Erreur de communication avec le serveur."