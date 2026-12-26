# Dépôt Flatpak d’Atelier

Un dépôt Flatpak est un dossier de fichiers signés, servi par un site ordinaire. Les utilisateurs l’ajoutent une fois, puis reçoivent les nouvelles versions avec `flatpak update` ou leur logithèque. Il ne dépend pas de Flathub, qui fournit seulement l’environnement KDE.

**État :** en ligne depuis le 26 décembre 2026, avec la 1.13.1. La clé de signature a pour empreinte `77E745D5DD3F080C58A10F91F4167BD9A70DA588`.

Ce guide utilise un dépôt GitHub séparé, `MaarekXL/flatpak`, publié par GitHub Pages à l’adresse `https://maarekxl.github.io/flatpak`. Les fichiers binaires restent ainsi hors du dépôt d’Atelier.

## Première mise en ligne

1. Créez la clé de signature. Une fenêtre demande une phrase secrète, à garder dans votre gestionnaire de mots de passe.

   ```sh
   gpg --quick-generate-key "Conky Atelier" rsa4096 sign never
   ```

2. Sauvegardez-la hors de l’ordinateur, par exemple sur une clé USB, et ne la mettez jamais dans un dépôt git. Si vous la perdez, chaque utilisateur devra réinstaller Atelier. Si quelqu’un la copie, il pourra signer de fausses mises à jour.

   ```sh
   gpg --armor --export-secret-keys "Conky Atelier" > /chemin/vers/la/cle-usb/conky-atelier-secret.asc
   ```

3. Sur GitHub, créez un dépôt public vide nommé `flatpak`, puis clonez-le.

   ```sh
   git clone https://github.com/MaarekXL/flatpak.git ~/flatpak-site
   ```

4. Depuis le dossier d’Atelier, construisez le Flatpak, puis le dépôt.

   ```sh
   ./packaging/build-flatpak.sh
   ```

   ```sh
   ./packaging/flatpak-repo.sh ~/flatpak-site https://maarekxl.github.io/flatpak "Conky Atelier"
   ```

5. Relisez le contenu de `~/flatpak-site`, puis envoyez-le.

   ```sh
   git -C ~/flatpak-site add -A
   ```

   ```sh
   git -C ~/flatpak-site commit -m "Conky Atelier 1.13.1"
   ```

   ```sh
   git -C ~/flatpak-site push
   ```

6. Dans les réglages du dépôt sur GitHub, ouvrez **Pages**, choisissez **Deploy from a branch**, puis la branche principale et le dossier `/ (root)`.
7. Quand la page répond, essayez la commande d’installation qu’elle affiche.

## Versions suivantes

Reprenez les étapes 4 et 5 dans le même dossier. Le script garde la version précédente et refuse une construction dont la version n’est pas celle du projet. GitHub peut mettre une dizaine de minutes à servir la nouvelle version.

## Contenu du site

| Fichier | Rôle |
|---|---|
| `index.html`, `demo.webp` | Page d’accueil en anglais et en français, depuis `packaging/flatpak/index.html` |
| `conky-atelier.flatpakref` | Installe Atelier et ajoute le dépôt en une commande |
| `conky-atelier.flatpakrepo` | Ajoute seulement le dépôt |
| `repo/` | L’application signée, environ 20 Mo par version |

Chaque version ajoute environ 20 Mo à l’historique git du dépôt `flatpak`.

## Essais du 26 décembre 2026

Dans un conteneur Ubuntu 24.04 avec Flatpak 1.14.6 et un serveur local :

- installation de la 1.13.0 avec le fichier `.flatpakref`, puis mise à jour vers la 1.13.1, avec les données conservées ;
- passage d’un Flatpak installé depuis un fichier à celui du dépôt : il faut d’abord le désinstaller, ce qui garde les données ;
- dépôt signé par une autre clé : la mise à jour n’est pas installée ;
- fiche de la 1.13.1 lue par les logithèques ;
- dépôt envoyé dans git, cloné, puis complété par une nouvelle version.

Depuis la vraie adresse, dans des conteneurs Ubuntu 24.04 et Linux Mint 22 : installation et démarrage de la 1.13.1. Les 618 fichiers en ligne sont identiques à ceux du dossier.

Non essayés : une vraie logithèque, un vrai bureau et une mise à jour depuis la vraie adresse.
