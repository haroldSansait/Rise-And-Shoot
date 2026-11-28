---
tags: [art, style, palette, pixel-art]
updated: 2026-11-28
---

# Art Direction

## Visual Identity
**Rise and Shoot** uses **crisp 16-bit top-down pixel art** inspired by *Soul Knight*—chunky readable silhouettes, high-contrast entities over desaturated dark-stone sci-fi dungeon floors, and bright emissive energy effects for projectiles and visors.

## Core Pixel-Art Rules
1. **Consistent Pixel Density (Mixels Forbidden):**
   - Environment tiles: `16x16` native px, scaled `3x` -> `48x48` on screen.
   - Standard characters (Hero, Scout, Trooper, Guard): `16x16` or `24x24` native px, scaled `3x` -> `48x48` or `72x72`.
   - Heavy Brute: `24x24` native px, scaled `3x`.
   - Jaredian General (Boss): `32x32` or `48x48` native px, scaled `3x` (`96x96` or `144x144`).
2. **Integer Nearest-Neighbor Scaling ONLY:**
   - ALWAYS use `pygame.transform.scale()` (or `pygame.transform.scale_by(surface, 3)`).
   - **NEVER** use `pygame.transform.smoothscale()` on pixel art (it creates muddy bilinear blur).
3. **1px Dark Silhouette Outline:**
   - Every character, prop, and pickup uses a dark navy/charcoal `#141824` 1px native outline so sprites never blend into floors.
4. **Top-Down 3/4 Perspective:**
   - Walls and crates show a visible top face + front vertical face (`~1/3` height) to give instant depth.
   - Characters cast a soft dark translucent oval shadow beneath their feet (`midbottom`).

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
| **Hero Visor / Blaster** | `#38F2FF` | `(56, 242, 255)` | Player visor, player plasma bolts, active portal |
| **Jaredian Armor Base** | `#5A5E70` | `(90, 94, 112)` | Base humanoid invader plating |
| **Scout Accent** | `#7CFF5B` | `(124, 255, 91)` | Scout visor & markings |
| **Trooper / Enemy Bullet** | `#FF3B5C` | `(255, 59, 92)` | Trooper trim & enemy projectiles (white `#FFFFFF` core!) |
| **Guard / Hazard Warning** | `#FFB020` | `(255, 176, 32)` | Guard visor, spike telegraph, Brute charge warning |
| **Brute / Boss P2 Enrage** | `#B832FF` | `(184, 50, 255)` | Brute trim, Jaredian General Phase 2 shift |
| **Hit Flash / Core Glow** | `#FFFFFF` | `(255, 255, 255)` | Boss hit-flash, projectile hot cores |

## Value Separation Rule
- **Floors:** Dark & muted (20–35% brightness) so eyes never strain.
- **Characters:** Mid-bright with dark outline (50–75% brightness).
- **Projectiles & Hazards:** Maximum brightness & saturation (90–100%) with white cores so players spot incoming threats instantly.

Related: [[Neon Pipeline Hub]] · [[Sprite and Texture Generation Workflow]] · [[Animation Standards]] · [[UI Design Standards]]
