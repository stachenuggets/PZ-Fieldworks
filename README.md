# PZ Fieldworks

A Project Zomboid mod that adds handheld farming equipment to the game.

## Status

Early development. No playable content yet.

## Planned equipment

Target version: Build 42.

| Equipment          | Power  | What it does                    |
|--------------------|--------|---------------------------------|
| Power Tiller       | Gas    | Breaks soil into furrows        |
| Bagging Mower      | Gas    | Collects grass as you cut       |
| Sprinkler Line     | Water  | Waters up to eight plots        |
| Seedbed Roller     | Manual | Prepares furrows for planting   |
| Single-Row Dibbler | Manual | Plants one seed per furrow      |
| Wheel Hoe          | Manual | Pulls weeds around crops        |

## Adding models

The layout below targets Build 42. Assets shared across game versions go in `common/`.

| Asset    | Folder                              |
|----------|-------------------------------------|
| Models   | `common/media/models_X/`            |
| Textures | `common/media/textures/`            |
| Anims    | `common/media/anims_X/`             |

- Use `.fbx` or `.x` for models and `.png` for textures.
- Use descriptive names with no spaces, such as `HandCultivator.fbx` and `HandCultivator.png`.
- Keep source files (such as `.blend`) out of `media/`.
