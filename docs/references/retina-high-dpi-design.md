# Reference: Designing for High-Resolution Displays & Retina Screens

**Source:** "How to Design for High-Resolution Displays and Retinas"  
**Author:** Jacob M., Founder and CEO at Monde Digital Agency  
**Published:** March 13, 2025  
**Platform:** LinkedIn

---

## Key Takeaways

### 1. Use High-Quality, Optimised Images

- Standard images appear pixelated on Retina (300+ PPI) screens.
- Provide 2× image sizes for retina (e.g. a 500px image → supply a 1000px version).
- Use the `srcset` HTML attribute to serve the right resolution per device automatically.
- Retina displays are standard on modern iPhones, iPads, MacBooks, and most Android flagships.

### 2. Use Vector Graphics (SVG)

- SVGs are resolution-independent — they remain sharp at any DPI.
- Use SVG for logos, icons, and illustrations instead of PNG/JPG rasters.
- SVGs are also smaller in file size, improving load performance.

### 3. Scalable CSS — Relative Units

- Avoid fixed `px` values for font sizes, padding, and layout.
- Use `rem`, `em`, or `vw` so elements scale proportionally.
- `font-size: 100%` on `html` respects the user's browser font preference.
- Use CSS media queries to target high-DPI screens:

  ```css
  @media (-webkit-min-device-pixel-ratio: 2), (min-resolution: 192dpi) { ... }
  ```

### 4. Typography for Sharpness & Readability

- Choose web-safe or system fonts designed for screen readability.
- Use `text-rendering: optimizeLegibility` and `-webkit-font-smoothing: antialiased`.
- Minimum body font size: **16px (1rem)**.
- Minimum secondary/label text: **0.8rem (12.8px)** — never below `0.75rem` for body copy.
- `line-height` should be at least **1.65–1.75** for body text.
- Heading `line-height` should be at least **1.3** (not 1.2) for easier scanning.

### 5. Performance — Lazy Loading

- High-resolution images increase page weight; use `loading="lazy"` on below-fold images.
- Combine with `srcset` to serve device-appropriate sizes.

---

## Accessibility for Vision-Impaired Users

These are not in the article but are directly related and were applied to the OGEAT site:

| Issue | Fix Applied |
| --- | --- |
| Invisible keyboard focus rings | `:focus-visible` with `2.5px solid brand-green` outline |
| Weak input focus shadow | Increased opacity from `0.12` to `0.28` |
| Tight heading line-height | Changed `1.2` → `1.3` |
| Tight body line-height | Changed `1.6` → `1.7` + `word-spacing: 0.02em` |
| Very small label text (12px) | `.75rem` bumped to `.8rem`; `.78rem` → `.82rem` |
| No skip navigation | Added `<a class="skip-link" href="#main-content">` |
| No reduced-motion support | Added `@media (prefers-reduced-motion: reduce)` |
| No high-contrast mode support | Added `@media (prefers-contrast: high)` |
| No HTML base font setting | Added `font-size: 100%` and antialiasing to `html` element |

---

## OGEAT Implementation Checklist

- [x] `html { font-size: 100%; text-rendering: optimizeLegibility; -webkit-font-smoothing: antialiased; }`
- [x] `body { line-height: 1.7; word-spacing: 0.02em; }`
- [x] Heading `line-height: 1.3`
- [x] `:focus-visible` global rule for keyboard navigation
- [x] Input focus ring opacity raised to `.28`
- [x] Minimum font sizes enforced at `.8rem`
- [x] Skip-to-main-content link (`<a class="skip-link" href="#main-content">`)
- [x] `@media (prefers-reduced-motion: reduce)` — disables transitions/animations
- [x] `@media (prefers-contrast: high)` — darkens muted text, thickens borders
- [ ] TODO: Add `srcset` to hero and showcase images for Retina sharpness
- [ ] TODO: Replace emoji icons with inline SVGs for vector crispness at high DPI
- [ ] TODO: Add `loading="lazy"` to below-fold images

---

## Further Reading

- [WCAG 2.1 Contrast Guidelines](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html) — 4.5:1 for normal text, 3:1 for large text
- [MDN: Responsive Images with srcset](https://developer.mozilla.org/en-US/docs/Learn/HTML/Multimedia_and_embedding/Responsive_images)
- [MDN: prefers-contrast](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-contrast)
- [MDN: prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)
