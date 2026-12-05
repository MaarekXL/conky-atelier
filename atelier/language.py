"""English source strings and their French translations."""
import os

FRENCH = {
    "The ConkyForge export is missing conky_datos.conf. Export the theme again.": "Le fichier conky_datos.conf manque dans l’export ConkyForge. Exporte de nouveau le thème.",
    "Conky could not load the theme.": "Conky n’a pas pu charger le thème.",
    "Could not restore the previous desktop.": "Impossible de rétablir le bureau précédent.",
    "Import a ConkyForge theme": "Importer un thème ConkyForge",
    "Choose a theme ZIP exported by ConkyForge.": "Choisis le ZIP d’un thème exporté par ConkyForge.",
    "The ConkyForge export is missing visuals.lua. Export the theme again.": "Le fichier visuals.lua manque dans l’export ConkyForge. Exporte de nouveau le thème.",
    "The ConkyForge export has an invalid Lua path.": "Le chemin Lua de l’export ConkyForge est invalide.",
    "Theme library": "Bibliothèque de thèmes",
    "Settings": "Réglages",
    "Local folder…": "Dossier local…",
    "Public GitHub repository…": "Dépôt GitHub public…",
    "Import": "Importer",
    "Add to desktop": "Ajouter au bureau",
    "Replace": "Remplacer",
    "Position on desktop…": "Placer sur le bureau…",
    "Rename…": "Renommer…",
    "Remove from desktop": "Retirer du bureau",
    "Delete from library…": "Supprimer de la bibliothèque…",
    "Importing…": "Importation en cours…",
    "Open Conky Atelier": "Ouvrir Conky Atelier",
    "Settings…": "Réglages…",
    "Quit manager": "Quitter le gestionnaire",
    "Replace all": "Tout remplacer",
    "No themes": "Aucun thème",
    "Import a theme to get started.": "Importe un thème pour commencer.",
    "On the desktop": "Sur le bureau",
    "In the library": "Dans la bibliothèque",
    "Import a folder": "Importer un dossier",
    "Import an archive": "Importer une archive",
    "Public GitHub repository": "Dépôt GitHub public",
    "Repository URL (https://github.com/…)": "Adresse du dépôt (https://github.com/…)",
    "Theme added to the library.": "Thème importé dans la bibliothèque.",
    "Rename theme": "Renommer le thème",
    "Name": "Nom",
    "Delete theme": "Supprimer le thème",
    "Delete the library copy of “{name}”?": "Supprimer la copie de « {name} » de la bibliothèque ?",
    "Theme component": "Élément du thème",
    "Preferences": "Préférences",
    "Restore the last selection": "Restaurer la dernière sélection",
    "Start a fixed selection": "Lancer une sélection fixe",
    "Start without themes": "Démarrer sans thème",
    "At sign-in": "À l’ouverture de session",
    "Fixed selection": "Sélection fixe",
    "Drag the frame • Enter to apply • Escape to cancel": "Déplace le cadre • Entrée pour appliquer • Échap pour annuler",
    "Theme placement": "Placement du thème",
    "Anchor point and margins in pixels": "Point d’ancrage et marges en pixels",
    "Drag into position on the desktop…": "Déplacer à la souris sur le bureau…",
    "Restore the theme’s original position": "Rétablir la position du thème",
    "Invalid path in archive.": "Chemin non autorisé dans l’archive.",
    "Archive exceeds 512 MiB or 12,000 entries.": "Archive trop grande (512 Mio ou 12 000 entrées maximum).",
    "The archive contains a symbolic link.": "L’archive contient un lien symbolique.",
    "The archive contains a link or a special file.": "L’archive contient un lien ou un fichier spécial.",
    "Enter the HTTPS URL of a public repository on github.com.": "Indique l’adresse HTTPS d’un dépôt public sur github.com.",
    "Invalid GitHub URL.": "Adresse GitHub invalide.",
    "Download exceeds 512 MiB.": "Téléchargement supérieur à 512 Mio.",
    "No Conky configuration found.": "Aucune configuration Conky détectée.",
    "Select a theme folder outside the library’s parent directories.": "Choisis un dossier de thème, pas un dossier parent de la bibliothèque.",
    "The folder contains a symbolic link: ": "Le dossier contient un lien symbolique : ",
    "The command failed.": "La commande a échoué.",
    "Conky exited during startup.": "Conky a quitté au lancement.",
    "Drag placement requires a running theme with an X11 window.": "Le placement à la souris nécessite un thème actif avec une fenêtre X11.",
    "Language": "Langue",
    "System language": "Langue du système"
}

current = "en"


def select(preference):
    global current
    locale = next((os.environ[key] for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
                   if os.environ.get(key)), "en")
    current = ("fr" if locale.lower().startswith("fr") else "en") if preference == "system" else preference
    return current


def tr(message):
    return FRENCH.get(message, message) if current == "fr" else message
