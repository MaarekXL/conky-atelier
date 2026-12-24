# Partager un modèle

Un modèle est une scène du Studio enregistrée dans un fichier `.atelier`. Il contient des objets, des images et des liaisons, mais aucun programme. [English](community-models.md)

## Préparer le fichier

1. Ouvrez votre scène dans le Studio et vérifiez-la avec les mesures de votre ordinateur.
2. Retirez les images et les textes personnels.
3. Choisissez **Exporter .atelier** dans le menu **Fichier**.
4. Remplissez le nom, l’auteur, la catégorie, la version et la licence.

L’export demande de confirmer vos droits sur les images et les modèles 3D.

## Choisir une licence

La licence est obligatoire. Écrivez son nom et son adresse, puis créditez les auteurs des images et des modèles 3D que vous utilisez.

| Licence | Ce qu’elle permet |
|---|---|
| CC0 1.0 | Tout usage, sans condition |
| CC BY 4.0 | Tout usage, en citant l’auteur |
| CC BY-SA 4.0 | Tout usage, en citant l’auteur et en gardant la même licence |

## Contrôler le fichier

Cette commande effectue les mêmes contrôles que la galerie :

```sh
python3 /usr/share/conky-atelier/community.py mon-modele.atelier
```

Le contrôle refuse :

- un fichier incomplet, modifié ou trop volumineux ;
- une scène qui sort du [format .atelier](format-atelier-v2.md) ;
- un modèle sans licence de partage.

Il ne vérifie pas que l’auteur possède vraiment les droits annoncés.
