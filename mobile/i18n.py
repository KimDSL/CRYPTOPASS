"""Internationalisation LARACRYPT (page 26 du cahier UI/UX).

La langue courante est lue dans les préférences SQLite (clé "lang",
défaut "fr"). tr() traduit une chaîne source française vers la langue
courante ; en français, la chaîne est renvoyée telle quelle. Les chaînes
absentes du dictionnaire restent en français (repli progressif).

L'application rebuild ses écrans au changement de langue : les libellés
statiques passent par les helpers create_label / create_button /
create_input qui appellent tr(). Les messages dynamiques sont traduits
aux points d'affectation avec i18n.tr(...).
"""

_LANG = {"code": "fr"}

EN = {
    # Commun
    "Retour": "Back",
    "Continuer": "Continue",
    "Précédent": "Previous",
    "Annuler": "Cancel",
    "Supprimer": "Delete",
    "Enregistrer": "Save",
    # Bienvenue (page 1)
    "Bienvenue dans\nLARACRYPT": "Welcome to\nLARACRYPT",
    "Votre authentificateur cryptographique hors ligne":
        "Your offline cryptographic authenticator",
    "RSA, ElGamal et Sac à dos (Merkle-Hellman)":
        "RSA, ElGamal and Merkle-Hellman Knapsack",
    "Commencer": "Get started",
    "Se connecter": "Sign in",
    "Utiliser sans compte": "Use without an account",
    # Présentation (page 2)
    "Découvrez LARACRYPT": "Discover LARACRYPT",
    "Authentification cryptographique": "Cryptographic authentication",
    "Générez vos codes avec RSA, ElGamal et Merkle-Hellman.":
        "Generate your codes with RSA, ElGamal and Merkle-Hellman.",
    "Gestion de vos comptes": "Manage your accounts",
    "Centralisez et gérez vos différents comptes dans une seule application.":
        "Centralize and manage your different accounts in a single application.",
    "Transfert hors ligne": "Offline transfer",
    "Transférez vos comptes entre téléphones sans connexion Internet.":
        "Transfer your accounts between phones without an Internet connection.",
    "Étape 1 sur 5": "Step 1 of 5",
    # Création du coffre (pages 3-4)
    "Sécurisez votre coffre": "Secure your vault",
    "Créez un mot de passe pour protéger vos comptes et vos paramètres cryptographiques.":
        "Create a password to protect your accounts and your cryptographic settings.",
    "Mot de passe": "Password",
    "Confirmer le mot de passe": "Confirm password",
    "Créer mon coffre": "Create my vault",
    "Trop court": "Too short",
    "Robustesse faible": "Weak strength",
    "Robustesse moyenne": "Medium strength",
    "Bonne robustesse": "Good strength",
    "Excellente robustesse": "Excellent strength",
    "Le mot de passe doit contenir au moins 4 caractères.":
        "The password must contain at least 4 characters.",
    "Les mots de passe ne correspondent pas.":
        "The passwords do not match.",
    "Compte créé avec succès.": "Account created successfully.",
    # Code PIN (page 5)
    "Ajouter un code PIN": "Add a PIN code",
    "Votre code PIN permettra de déverrouiller rapidement LARACRYPT. Choisissez 4 ou 6 chiffres.":
        "Your PIN code will let you unlock LARACRYPT quickly. Choose 4 or 6 digits.",
    "Le code doit contenir 4 ou 6 chiffres.":
        "The code must contain 4 or 6 digits.",
    "Confirmez votre code PIN.": "Confirm your PIN code.",
    "Les codes ne correspondaient pas. Choisissez un nouveau code.":
        "The codes did not match. Choose a new code.",
    "Code PIN enregistré.": "PIN code saved.",
    # Biométrie (page 6)
    "Déverrouillage biométrique": "Biometric unlock",
    "Utilisez votre empreinte digitale pour accéder rapidement à votre coffre.":
        "Use your fingerprint to access your vault quickly.",
    "Facultatif : le code PIN et le mot de passe restent toujours disponibles en secours.":
        "Optional: the PIN code and password always remain available as backup.",
    "Activer la biométrie": "Enable biometrics",
    "Plus tard": "Later",
    "Préférence enregistrée. La biométrie sera proposée sur un téléphone compatible.":
        "Preference saved. Biometrics will be offered on a compatible phone.",
    # Configuration terminée (page 7)
    "Votre coffre est prêt !": "Your vault is ready!",
    "Vous pouvez maintenant commencer à ajouter vos comptes dans LARACRYPT.":
        "You can now start adding your accounts to LARACRYPT.",
    "Accéder à mes comptes": "Access my accounts",
    # Connexion (Verrou local)
    "Verrou local": "Local lock",
    "E-mail ou nom d'utilisateur": "Email or username",
    "Déverrouiller": "Unlock",
    "Aucun compte local avec cet identifiant.":
        "No local account with this identifier.",
    "Mot de passe incorrect.": "Incorrect password.",
    "Connexion réussie.": "Login successful.",
    "Adresse e-mail invalide.": "Invalid email address.",
    "Le nom d'utilisateur est requis.": "Username is required.",
    "E-mail ou nom d'utilisateur déjà utilisé.":
        "Email or username already in use.",
    "Mot de passe actuel incorrect.": "Current password incorrect.",
    "Mot de passe modifié avec succès.": "Password changed successfully.",
    "Aucun compte local.": "No local account.",
    # Accueil et menu latéral (pages 7-9)
    "Rechercher des comptes": "Search accounts",
    "Ajouter un compte": "Add an account",
    "Accueil": "Home",
    "Scanner un QR code": "Scan a QR code",
    "Transférer des comptes": "Transfer accounts",
    "Comparer les algorithmes": "Compare algorithms",
    "Vérificateur cryptographique": "Cryptographic verifier",
    "Paramètres": "Settings",
    "À propos": "About",
    "Coffre déverrouillé": "Vault unlocked",
    "Verrouiller le coffre": "Lock vault",
    "Aucun compte pour l'instant.\nUtilisez « Ajouter un compte » ci-dessous.":
        "No accounts yet.\nUse « Add an account » below.",
    # Paramètres (page 24)
    "Apparence": "Appearance",
    "Thème clair / sombre": "Light / dark theme",
    "Choisissez le thème, changement immédiat":
        "Choose the theme, immediate change",
    "Langue": "Language",
    "Sécurité": "Security",
    "Mot de passe, PIN, biométrie, verrouillage automatique":
        "Password, PIN, biometrics, automatic lock",
    "Comptes": "Accounts",
    "Sauvegarde et restauration": "Backup and restore",
    "Fichier local chiffré par mot de passe":
        "Local file encrypted with a password",
    "Informations": "Information",
    "Temps de génération et de vérification":
        "Generation and verification times",
    "À propos de LARACRYPT": "About LARACRYPT",
    "Version et description du projet": "Version and project description",
    # Thème (page 25)
    "Choisissez le thème de LARACRYPT. Le changement est immédiat et conservé.":
        "Choose the LARACRYPT theme. The change is immediate and saved.",
    "Clair": "Light",
    "Sombre": "Dark",
    # Langue (page 26)
    "Langue de l'application. Le changement est immédiat et conservé.":
        "App language. The change is immediate and saved.",
    "Sélectionnée": "Selected",
    "Appuyer pour choisir": "Tap to choose",
    # Sécurité (page 27)
    "Coffre local": "Local vault",
    "Modifier le mot de passe": "Change password",
    "Protéger l'accès au coffre": "Protect vault access",
    "Modifier le code PIN": "Change PIN code",
    "Déverrouillage rapide": "Quick unlock",
    "Accès et confidentialité": "Access and privacy",
    "Biométrie": "Biometrics",
    "Activée": "Enabled",
    "Désactivée": "Disabled",
    "Verrouillage automatique": "Automatic lock",
    "Jamais · touchez pour changer": "Never · tap to change",
    "1 minute · touchez pour changer": "1 minute · tap to change",
    "5 minutes · touchez pour changer": "5 minutes · tap to change",
    "15 minutes · touchez pour changer": "15 minutes · tap to change",
    "Effacer le presse-papiers": "Clear clipboard",
    "Activé · effacement après 30 s": "Enabled · cleared after 30 s",
    "Désactivé": "Disabled",
    "Mot de passe du coffre": "Vault password",
    "Mot de passe actuel": "Current password",
    "Nouveau mot de passe": "New password",
    "Confirmer le nouveau mot de passe": "Confirm new password",
    "Enregistrer le mot de passe": "Save password",
    "Code PIN": "PIN code",
    "PIN actuel": "Current PIN",
    "Nouveau PIN (4 ou 6 chiffres)": "New PIN (4 or 6 digits)",
    "Confirmer le nouveau PIN": "Confirm new PIN",
    "Enregistrer le PIN": "Save PIN",
    "PIN actuel incorrect.": "Current PIN incorrect.",
    "Le PIN doit contenir 4 ou 6 chiffres.":
        "The PIN must contain 4 or 6 digits.",
    "Les PIN ne correspondent pas.": "The PINs do not match.",
    "PIN modifié avec succès.": "PIN changed successfully.",
    # Sauvegarde (page 28)
    "Sauvegarde locale": "Local backup",
    "Créer une sauvegarde": "Create a backup",
    "Exportez vos comptes dans un fichier chiffré":
        "Export your accounts to an encrypted file",
    "Restaurer une sauvegarde": "Restore a backup",
    "Récupérez vos comptes depuis un fichier existant":
        "Recover your accounts from an existing file",
    "La sauvegarde chiffre vos comptes et vos préférences avec votre mot de passe. Elle ne contient pas le mot de passe du coffre : chaque téléphone garde le sien.":
        "The backup encrypts your accounts and preferences with your password. It does not contain the vault password: each phone keeps its own.",
    "Le fichier contiendra vos comptes et vos préférences, chiffrés avec votre mot de passe. Le mot de passe du coffre n'est pas inclus.":
        "The file will contain your accounts and preferences, encrypted with your password. The vault password is not included.",
    "Mot de passe de sauvegarde": "Backup password",
    "Emplacement du fichier :": "File location:",
    "Chiffrer et enregistrer": "Encrypt and save",
    "Fichier de sauvegarde :": "Backup file:",
    "Chemin du fichier .larabackup": ".larabackup file path",
    "Parcourir les fichiers": "Browse files",
    "Déchiffrer et vérifier": "Decrypt and verify",
    "Importer les comptes": "Import accounts",
    "Sauvegarde vérifiée et authentique.": "Backup verified and authentic.",
    "Choisir une sauvegarde": "Choose a backup",
    "Choisir ce fichier": "Choose this file",
    # À propos (page 29)
    "Projet d'ingénierie à but expérimental et pédagogique.":
        "Engineering project for experimental and educational purposes.",
    "Informations sur les algorithmes": "Algorithm information",
    "RSA, ElGamal et Merkle-Hellman": "RSA, ElGamal and Merkle-Hellman",
    "LARACRYPT est une application expérimentale d'authentification cryptographique intégrant RSA, ElGamal et Merkle-Hellman. Elle permet la génération et la vérification locale de codes d'authentification dans une architecture fonctionnant hors connexion.":
        "LARACRYPT is an experimental cryptographic authentication application integrating RSA, ElGamal and Merkle-Hellman. It allows local generation and verification of authentication codes in an offline architecture.",
    # Vérificateur (page 23)
    "Testez la validation des codes générés par les moteurs cryptographiques de LARACRYPT. Simulation locale : aucun serveur distant.":
        "Test the validation of codes generated by the LARACRYPT cryptographic engines. Local simulation: no remote server.",
    "Enrôlement d'un service simulé": "Enrollment of a simulated service",
    "Nom du service (ex : ENSPM)": "Service name (e.g. ENSPM)",
    "Identifiant du compte": "Account identifier",
    "Générer le QR d'enrôlement": "Generate enrollment QR code",
    "Ajouter ce compte au coffre (simulation de scan)":
        "Add this account to the vault (scan simulation)",
    "Vérification d'un code": "Verify a code",
    "Code à 6 chiffres": "6-digit code",
    "Vérifier le code": "Verify the code",
    "Tester un code expiré": "Test an expired code",
    "Scénarios de test": "Test scenarios",
    "Aucun compte enrôlé": "No enrolled account",
    "Authentification réussie": "Authentication successful",
    "Authentification échouée": "Authentication failed",
    "Code incorrect": "Incorrect code",
    "Code expiré": "Expired code",
    "Preuve invalide": "Invalid proof",
    "Paramètres incorrects": "Incorrect parameters",
    "Clé invalide": "Invalid key",
    "Code déjà utilisé": "Code already used",
    "Vérification échouée": "Verification failed",
    "Scénarios exécutés": "Scenarios executed",
    "Scénarios indisponibles": "Scenarios unavailable",
}


def set_language(code):
    """Définit la langue courante (« fr » ou « en »)."""
    _LANG["code"] = code if code in ("fr", "en") else "fr"


def get_language():
    return _LANG["code"]


def tr(text):
    """Traduit une chaîne source française vers la langue courante."""
    if _LANG["code"] == "fr" or not text:
        return text
    return EN.get(text, text)
