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
    # Complement : comptes, QR, transfert, algorithmes, messages.
    "Copier": "Copy",
    "Détails": "Details",
    "Code copié dans le presse-papiers": "Code copied to the clipboard",
    "erreur": "error",
    "Supprimer ce compte ?": "Delete this account?",
    "Choisissez comment ajouter ce compte dans LARACRYPT.": "Choose how to add this account to LARACRYPT.",
    "Saisir les détails du compte": "Enter the account details",
    "Ex : Google (alex.martin@gmail.com)": "E.g. Google (alex.martin@gmail.com)",
    "Ex : alex.martin@gmail.com": "E.g. alex.martin@gmail.com",
    "Le compte dérive son code du compteur temporel (30 s).\nLes clés de simulation sont générées sur l'appareil.": "The account derives its code from the time counter (30 s).\nSimulation keys are generated on the device.",
    "Ajouter au coffre": "Add to vault",
    "Le nom du compte est requis.": "The account name is required.",
    "Un compte identique (service et identifiant) existe déjà.": "An identical account (service and identifier) already exists.",
    "Compte ajouté.": "Account added.",
    "Détails du compte": "Account details",
    "Les paramètres privés ne sont jamais affichés.": "Private parameters are never displayed.",
    "Modifier": "Edit",
    "Copier le code": "Copy the code",
    "Partager (QR)": "Share (QR)",
    "Supprimer ce compte": "Delete this account",
    "Modifier le compte": "Edit account",
    "Ex : Google": "E.g. Google",
    "Ex : larissa@gmail.com": "E.g. larissa@gmail.com",
    "Changer d'algorithme demande une nouvelle configuration cryptographique : créez un nouveau compte avec « Ajouter un compte ».": "Changing algorithm requires a new cryptographic configuration: create a new account with « Add an account ».",
    "Partager la configuration": "Share the configuration",
    "Le QR code est chiffré avec ce mot de passe : les clés du compte ne circulent jamais en clair.": "The QR code is encrypted with this password: the account keys never travel in plain text.",
    "Générer le QR code": "Generate the QR code",
    "Enregistrer l'image": "Save the image",
    "Plein écran": "Full screen",
    "Le mot de passe de partage est requis.": "The share password is required.",
    "Les deux mots de passe ne correspondent pas.": "The two passwords do not match.",
    "Échec de génération du QR code.": "QR code generation failed.",
    "QR code généré et chiffré.": "QR code generated and encrypted.",
    "Générez d'abord le QR code.": "Generate the QR code first.",
    "Scanner un code QR": "Scan a QR code",
    "Placez le code QR (RSA, Merkle-Hellman ou ElGamal)\ndans le cadre pour le scanner.": "Place the QR code (RSA, Merkle-Hellman or ElGamal)\nin the frame to scan it.",
    "Importer une image QR": "Import a QR image",
    "Décodeur QR indisponible sur cet appareil.\nImportez une image QR ou saisissez la clé manuellement.": "QR decoder unavailable on this device.\nImport a QR image or enter the key manually.",
    "Caméra indisponible sur cet appareil.\nImportez une image QR depuis la galerie ci-dessous.": "Camera unavailable on this device.\nImport a QR image from the gallery below.",
    "QR code non reconnu : ce n'est pas un format LARACRYPT.": "Unrecognized QR code: this is not a LARACRYPT format.",
    "Choisir cette image": "Choose this image",
    "Décodeur QR indisponible : utilisez la saisie manuelle.": "QR decoder unavailable: use manual entry.",
    "Aucun code QR LARACRYPT détecté dans cette image.": "No LARACRYPT QR code detected in this image.",
    "QR code non reconnu : un transfert attend des QR codes de transfert LARACRYPT.": "Unrecognized QR code: a transfer expects LARACRYPT transfer QR codes.",
    "QR code non reconnu : paramètres LARACRYPT manquants.": "Unrecognized QR code: missing LARACRYPT parameters.",
    "Ce QR code est un partage chiffré.\nSaisissez le mot de passe de partage.": "This QR code is an encrypted share.\nEnter the share password.",
    "Mot de passe de partage": "Share password",
    "Déchiffrer": "Decrypt",
    "Le mot de passe est requis.": "The password is required.",
    "Déchiffrement…": "Decrypting…",
    "Aperçu du compte importé": "Imported account preview",
    "Importer le compte": "Import the account",
    "Le transfert fonctionne sans connexion Internet : les QR codes seuls suffisent. Les données sont chiffrées avec un mot de passe temporaire que vous choisissez.": "Transfer works without an Internet connection: QR codes alone are enough. The data is encrypted with a temporary password you choose.",
    "Sélectionner les comptes": "Select accounts",
    "Tout sélectionner": "Select all",
    "Tout désélectionner": "Deselect all",
    "Aucun compte enregistré.": "No accounts saved.",
    "Sélectionnez au moins un compte à exporter.": "Select at least one account to export.",
    "Protéger votre transfert": "Protect your transfer",
    "Définissez un mot de passe temporaire pour protéger les données de vos comptes.": "Set a temporary password to protect your account data.",
    "Mot de passe de transfert": "Transfer password",
    "Chiffrer et continuer": "Encrypt and continue",
    "Le mot de passe de transfert est requis.": "The transfer password is required.",
    "Chiffrement et découpage en cours…": "Encrypting and splitting…",
    "Transfert sécurisé": "Secured transfer",
    "Suivant": "Next",
    "Terminer": "Finish",
    "Importer un transfert": "Import a transfer",
    "Scannez les QR codes de transfert présentés par l'ancien téléphone.": "Scan the transfer QR codes shown by the old phone.",
    "Scanner un QR": "Scan a QR code",
    "Importer depuis la galerie": "Import from gallery",
    "Déchiffrer le transfert": "Decrypt the transfer",
    "Deux transferts différents ont été mélangés : recommencez depuis le début.": "Two different transfers were mixed: start over from the beginning.",
    "Fragment de transfert invalide.": "Invalid transfer fragment.",
    "Déchiffrement du transfert…": "Decrypting the transfer…",
    "Comptes prêts à être importés": "Accounts ready to be imported",
    "Retour à l'accueil": "Back to home",
    "Le nom du service est requis.": "The service name is required.",
    "Générez d'abord un QR d'enrôlement.": "Generate an enrollment QR code first.",
    "Aucun compte enrôlé.": "No enrolled account.",
    "Algorithmes & temps": "Algorithms & times",
    "Lancer la comparaison": "Run the comparison",
    "Mesures moyennes sur plusieurs fenêtres de 30 s ; les temps varient selon l'appareil. La génération des clés ElGamal (premier sûr) peut prendre plusieurs secondes.": "Average measurements over several 30 s windows; times vary depending on the device. ElGamal key generation (safe prime) can take several seconds.",
    "Mesure en cours… (la génération des clés ElGamal peut prendre plusieurs secondes)": "Measurement in progress… (ElGamal key generation can take several seconds)",
    "Les nouveaux mots de passe ne correspondent pas.": "The new passwords do not match.",
    "Choisissez un emplacement pour le fichier.": "Choose a location for the file.",
    # Complement 2 : popups, scenarios, details techniques.
    "Image enregistrée dans : ": "Image saved to: ",
    "Images enregistrées dans : ": "Images saved to: ",
    "Sauvegarde chiffrée enregistrée : ": "Encrypted backup saved: ",
    "Choisir une image QR": "Choose a QR image",
    "Partage chiffré": "Encrypted share",
    "%d compte(s) sélectionné(s) sur %d": "%d account(s) selected out of %d",
    "Échec du transfert : ": "Transfer failed: ",
    "Code correct": "Correct code",
    "Preuve altérée": "Altered proof",
    "Compte inexistant": "Nonexistent account",
    "Clés invalides : ": "Invalid keys: ",
    "Code actuel · renouvellement dans ": "Current code · refresh in ",
    "Code soumis : ": "Submitted code: ",
    "fenêtre ": "window ",
    "s restantes": "s remaining",
    "vérification en": "verification in",
    "valide": "valid",
    "refusé": "rejected",
    "Algorithme inconnu : ": "Unknown algorithm: ",
    "Compteur expiré : dérive de ": "Expired counter: drift of ",
    " fenêtre(s).": " window(s).",
    "Le code soumis doit être une chaîne de 6 chiffres.": "The submitted code must be a 6-digit string.",
    "Preuve absente ou de format invalide.": "Proof missing or invalid format.",
    "La preuve ne passe pas la vérification cryptographique pour ce compteur.": "The proof does not pass cryptographic verification for this counter.",
    "Le code soumis ne correspond pas à la preuve vérifiée.": "The submitted code does not match the verified proof.",
    "Ce compteur a déjà été consommé.": "This counter has already been consumed.",
    # Complement 3 : verrouillage (page 30) et erreurs (page 31).
    "Coffre verrouillé": "Vault locked",
    "Utiliser mon mot de passe": "Use my password",
    "Utiliser mon code PIN": "Use my PIN code",
    "Coffre déverrouillé.": "Vault unlocked.",
    "Code PIN incorrect.": "Incorrect PIN code.",
    "Trop de tentatives incorrectes. Réessaie dans 30 s.": "Too many incorrect attempts. Try again in 30 s.",
    "La génération des clés a échoué. Réessaie.": "Key generation failed. Try again.",
    "Impossible de lire cette image. Vérifie le fichier.": "Cannot read this image. Check the file.",
    "Le chiffrement du transfert a échoué. Réessaie.": "Transfer encryption failed. Try again.",
    "Déchiffrement impossible : mot de passe incorrect ou données corrompues.": "Decryption failed: incorrect password or corrupted data.",
    "L'enrôlement a échoué. Réessaie.": "Enrollment failed. Try again.",
    "La comparaison a échoué. Réessaie.": "Comparison failed. Try again.",
    # Complement 4 : profils utilisateurs.
    "E-mail": "Email",
    "Nom d'utilisateur": "Username",
    "Ajouter un compte utilisateur": "Add a user account",
    "Créer le profil": "Create the profile",
    "Aucun profil sélectionné": "No profile selected",
    "Créez un profil local : e-mail, nom d'utilisateur et mot de passe.": "Create a local profile: email, username and password.",
    # Complement 10 : galerie MediaStore.
    "Échec de lecture de la galerie.": "Failed to read the gallery.",
    "Aucune image trouvée dans la galerie.": "No image found in the gallery.",
    # Complement 9 : diagnostic galerie.
    "Échec de lecture de l'image.": "Failed to read the image.",
    # Complement 8 : scanner caméra et galerie Android.
    "Scanner avec la caméra": "Scan with camera",
    "Aucune image sélectionnée.": "No image selected.",
    # Complement 7 : partage simplifié et options d import.
    "Le QR code est chiffré avec la clé secrète du compte. Sur l'autre téléphone, saisis cette clé pour importer la configuration.": "The QR code is encrypted with the account secret key. On the other phone, enter this key to import the configuration.",
    "La clé secrète du compte est vide.": "The account secret key is empty.",
    "Ce QR code est un partage chiffré.\nSaisis la clé secrète du compte.": "This QR code is an encrypted share.\nEnter the account secret key.",
    "Clé secrète du compte": "Account secret key",
    "Clé secrète incorrecte ou QR code corrompu.": "Wrong secret key or corrupted QR code.",
    "Importer le code QR": "Import QR code",
    "Importer une image du code QR": "Import a QR code image",
    # Complement 6 : transfert chiffre avec le secret du coffre.
    "Générer des QR codes chiffrés pour transférer vos comptes vers un autre appareil.": "Generate encrypted QR codes to transfer your accounts to another device.",
    "Le transfert fonctionne sans Internet : les QR codes chiffrés suffisent. Le mot de passe ou le code PIN de l'ancien coffre déchiffre le transfert sur le nouveau téléphone.": "Transfer works without Internet: the encrypted QR codes are enough. The source vault password or PIN code decrypts the transfer on the new phone.",
    "Ce secret servira aussi à déchiffrer le transfert sur l'autre téléphone.": "This secret will also be used to decrypt the transfer on the other phone.",
    "Mot de passe ou code PIN de l'ancien coffre": "Source vault password or PIN code",
    "Tous les fragments sont reçus. Saisis le mot de passe ou le code PIN pour déchiffrer.": "All fragments received. Enter the source password or PIN code to decrypt.",
    "Le mot de passe ou code PIN est requis.": "The password or PIN code is required.",
    # Complement 5 : clé utilisateur et transfert simplifié.
    "Nom de code": "Code name",
    "Ex : Google, GitHub, Banque": "E.g. Google, GitHub, Bank",
    "Clé secrète": "Secret key",
    "Ta clé secrète": "Your secret key",
    "Ta clé secrète sert de graine pour dériver les paramètres cryptographiques de l'algorithme choisi. Elle est masquée à l'affichage.": "Your secret key seeds the derivation of the cryptographic parameters of the chosen algorithm. It is masked on screen.",
    "Le nom de code est requis.": "The code name is required.",
    "La clé secrète est requise.": "The secret key is required.",
    "Dérivation des paramètres…": "Deriving parameters…",
    "Clé : ••••••": "Key: ••••••",
    "Confirmer ton identité": "Confirm your identity",
    "Confirme ton mot de passe du coffre ou ton code PIN pour autoriser l'export des comptes.": "Confirm your vault password or PIN code to authorize exporting accounts.",
    "Mot de passe du coffre ou code PIN": "Vault password or PIN code",
    "Confirmer et générer le QR": "Confirm and generate QR",
    "La confirmation est requise.": "Confirmation is required.",
    "Identité non confirmée.": "Identity not confirmed.",
    "Génération des QR codes…": "Generating QR codes…",
    "La génération du transfert a échoué. Réessaie.": "Transfer generation failed. Try again.",
    "Tous les fragments sont reçus. Finalisation de l'import.": "All fragments received. Finalizing import.",
    "Réassemblage du transfert…": "Reassembling the transfer…",
    "Le transfert est incomplet ou corrompu.": "The transfer is incomplete or corrupted.",
    "Générer des QR codes pour transférer vos comptes vers un autre appareil.": "Generate QR codes to transfer your accounts to another device.",
    "Le transfert fonctionne sans Internet et sans mot de passe : les QR codes seuls suffisent. L'autre téléphone doit avoir LARACRYPT et scanner les QR codes.": "Transfer works without Internet and without a password: QR codes alone are enough. The other phone must have LARACRYPT and scan the QR codes.",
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
