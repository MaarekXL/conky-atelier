# Share a model

A model is a Studio scene saved in an `.atelier` file. It contains objects, images and links, but no program. [Français](modeles-communaute.md)

## Prepare the file

1. Open your scene in the Studio and check it with the readings of your computer.
2. Remove personal images and texts.
3. Choose **Export .atelier** in the **File** menu.
4. Fill in the name, author, category, version and license.

The export asks you to confirm your rights to the images and the 3D models.

## Choose a license

The license is required. Write its name and address, then credit the authors of the images and 3D models you use.

| License | What it allows |
|---|---|
| CC0 1.0 | Any use, without conditions |
| CC BY 4.0 | Any use, with credit to the author |
| CC BY-SA 4.0 | Any use, with credit to the author and the same license |

## Check the file

This command runs the same checks as the gallery:

```sh
python3 /usr/share/conky-atelier/community.py my-model.atelier
```

The check refuses:

- a file that is incomplete, altered or too large;
- a scene outside the [.atelier format](atelier-format.md);
- a model without a license for sharing.

It does not verify that the author really owns the rights they state.
