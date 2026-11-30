---
tags: [art, style, palette, pixel-art]
updated: 2026-11-30
---

# Art Direction

## Visual Identity
**Rise and Shoot** uses **crisp 16-bit top-down pixel art** inspired by *Soul Knight*—chunky readable silhouettes, high-contrast entities over desaturated dark-stone sci-fi dungeon floors, and bright emissive energy effects for projectiles and visors.

## Core Pixel-Art Rules
1. **Consistent Pixel Density (Mixels Forbidden):**
   - Environment tiles & props: `24x24` native px, scaled `2x` (`PIXEL_SCALE = 2`) -> `48x48` on screen (`TILE_SIZE`).
   - Playable vessels (Harold, MJ, Bai, Dale), Ghost, Scout, Trooper, Guard, summons: `24x24` native, `2x` -> `48x48`.
   - Heavy Brute: `32x32` native, `2x` -> `64x64`.
   - Jaredian General: Human Form `32x32` native (`2x` -> `64x64`); Mech phases `48x48` native (`2x` -> `96x96`); Intro portrait `64x64` native (`3x` -> `192x192`); Mt. Kanlaon `48x48` native; Lobby portal `48x48` native.
   - Menu showcase poses use `4x` scale (`96x96`) of the idle row.
2. **Integer Nearest-Neighbor Scaling ONLY:**
   - ALWAYS use `pygame.transform.scale()` with integer factors; the final `960x640` canvas is also scaled with `pygame.transform.scale` (letterboxed 3:2).
   - **NEVER** use `pygame.transform.smoothscale()` on pixel art (muddy bilinear blur).
3. **1px Dark Silhouette Outline:**
   - Every character, prop, and pickup uses a dark navy/charcoal `#141824` 1px native outline so sprites never blend into floors.
4. **Top-Down 3/4 Perspective:**
   - Walls and crates show a visible top face + front vertical face (`~1/3` height) to give instant depth.
   - Characters cast a soft dark translucent oval shadow beneath their feet (`midbottom`), pre-baked once in `AssetManager`.
5. **Pre-Cached Visual Variants (zero per-frame allocation):**
   - **Hit-flash:** pure-white silhouette per frame (`make_hit_flash`).
   - **Stealth:** reduced-opacity violet-tinted copy (`make_stealth_copy`, alpha `92`) for Dale and his two weapons only.

---

## Sprite & Tile Sheet Inventory (current build)

| Sheet | Contents | Notes |
| :--- | :--- | :--- |
| `ghost_sheet.png` | Ghost `float_idle`, `float_move`, `possess_dive` | Lobby possession avatar |
| `harold_sheet.png` · `mj_sheet.png` · `bai_sheet.png` | Playable vessels, 6 rows x 4 cols | `dormant`, `eyes_ignite`, `idle`, `walk`, `attack`, `ability`/`hit`/`death` |
| **`dale_sheet.png`** | 4th vessel (Stealth Ops, violet accents) | Same 6-row layout **plus pre-cached stealth alpha copies** of every frame |
| `hero_sheet.png` | Fallback hero 4x4 sheet | Standard 4-row layout |
| `jaredian_scout.png` · `_trooper.png` · `_guard.png` | `24x24` Jaredians | Standard 4-row layout |
| `jaredian_brute.png` | `32x32` Brute | Standard 4-row layout |
| **`jared_human_sheet.png`** | Boss Phase 1 Human Form (`32x32`, 5 rows) | `idle`, `walk`, `pistol_shoot`/`attack`, `command_groom`, `hit`/`mount`/`death` |
| **`jaredian_general_p2.png`** | Boss Phase 2 **open-cockpit Battle Mech** (`48x48`, 4x4) | Standard 4-row layout |
| **`jaredian_general_p3.png`** | Boss Phase 3 **Overdrive Mech** (`48x48`, 4x4) | Standard 4-row layout; faster animation clock |
| **`jared_cutscene_sheet.png`** | Intro close-up portrait (`64x64`, 2 rows x 4) | `talk_idle`, `talk_gesture` |
| **`jareds_mask.png`** | Loot drop / trophy / Victory icon (`24x24`, 4 frames) | Floating glowing animation |
| `summon_npa_soldier.png` · `summon_jett.png` · `summon_kanlaon.png` | Ability summons | Soldier / Jett `24x24`; Kanlaon `48x48` |
| **`weapons.png`** | Held weapons, `24x12` cells, 2 cols (idle, fire) x 9 rows | Rows: `pistol`, `ak47`, `vandal`, `karambit`, `m16`, `hands`, `shotgun`, **`glock17`**, **`sniper`**; Glock & Sniper get stealth copies |
| `dungeon_tileset.png` | Floors, walls, crate / pillar / barricade, UI icons, spikes, exit portal (`8x4`) | Floor, wall, boss-floor variants |
| **`dungeon_props.png`** | Animated machinery (generator / server / turbine, 4 frames each), crate intact / cracked, explosive barrel idle / flash, medkit pickup (`4x5`) | Interactive props for scrolling maps |
| **`lobby_tileset.png`** (upgraded, `240x144`) | Auto-tiled royal red carpet (center, edges, corners, inner corners), Trophy Pedestal, 4 vessel pedestals, torches, consoles, weapon rack, locker, bookshelf, plant, banners, `48x48` portal | Drives the Sanctuary Lobby |
| `projectiles.png` · `effects.png` · `ability_vfx.png` | Bullets / orbs / missiles, one-shot VFX, ability VFX | See [[2D VFX and Feedback Workflow]] |
| **`portal_glow.png`** (`384x96`, `4x1`) | 4-frame `96x96` RGBA radial cyan/violet/gold aura + rune ring & sparkles | Rendered additively behind active Lobby & Level Exit portals |

*(`assets/sprites/jaredian_general_p1.png` still exists on disk but is not loaded; Phase 1 uses `jared_human_sheet.png`.)*

---

## Canonical Color Palette Tokens

| Role | Hex | RGB | Usage |
| :--- | :---: | :---: | :--- |
| **Deep Void / Outline** | `#141824` | `(20, 24, 36)` | Sprite outlines, UI borders, void backdrop |
| **Dungeon Floor Base** | `#252A3A` | `(37, 42, 58)` | Main stone/metal floor tiles (low saturation!) |
| **Dungeon Floor Accent** | `#31384D` | `(49, 56, 77)` | Tile cracks, grates, panel highlights |
| **Wall / Cover Top** | `#4A5572` | `(74, 85, 114)` | Solid walls, barricade tops |
| **Wall / Cover Front** | `#343C54` | `(52, 60, 84)` | Front face shading for 3/4 depth |
| **Hero Armor Primary** | `#2E7CF6` | `(46, 124, 246)` | Player defender suit |
| **Cyan Visor / Bolt** | `#38F2FF` | `(56, 242, 255)` | Player visor, plasma bolts, active portal, MJ accent |
| **Scout Accent / Lime** | `#7CFF5B` | `(124, 255, 91)` | Scout visor & markings |
| **Crimson / Enemy Bullet** | `#FF3B5C` | `(255, 59, 92)` | Trooper trim & enemy projectiles (white `#FFFFFF` core!) |
| **Amber / Hazard Warning** | `#FFB020` | `(255, 176, 32)` | Guard visor, spike telegraph, Brute charge warning, Harold accent |
| **Fiery Orange** | — | `(255, 118, 42)` | Bai / Kanlaon accent |
| **Violet** | `#B832FF` | `(184, 50, 255)` | Brute trim, Boss glow, Dale accent family |
| **HP Fill (Crimson)** | `#E83B55` | `(232, 59, 85)` | HUD HP bar fill (highlight `(255, 130, 148)`) |
| **Silver Shield** | `#C8D2E0` | `(200, 210, 224)` | HUD Shield bar fill (sheen `#F0F6FF`, edge `#7D8899`) |
| **Hit Flash / Core Glow** | `#FFFFFF` | `(255, 255, 255)` | Hit-flash, projectile hot cores |

## Value Separation Rule
- **Floors:** Dark & muted (20–35% brightness) so eyes never strain.
- **Characters:** Mid-bright with dark outline (50–75% brightness).
- **Projectiles & Hazards:** Maximum brightness & saturation (90–100%) with white cores so players spot incoming threats instantly.
- **Stealth (Dale):** drops to ~36% opacity with a violet tint so the player remains locatable but clearly "cloaked".

Related: [[Neon Pipeline Hub]] · [[Sprite and Texture Generation Workflow]] · [[Animation Standards]] · [[UI Design Standards]]
