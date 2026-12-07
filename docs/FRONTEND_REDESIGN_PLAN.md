# NovaMart Frontend Redesign Plan

**Codename: "NovaMart Aurora"**
Goal: turn the storefront from "clean and correct" into a world-class, premium, motion-rich
e-commerce experience, without changing the stack (Django templates + vanilla CSS/JS, no build step),
without breaking the 170 automated tests, and without sacrificing accessibility or performance.

---

## 0. Research summary (what top-tier 2026 e-commerce frontends do)

Sources reviewed: Awwwards E-Commerce winners (Epione, Nama, Shopify Editions, Patike Webshop,
Tonal, Farmer Gracy), Chrome docs on Scroll-Driven Animations and Cross-Document View Transitions.

Patterns that separate "good" from "world-class":

1. **One signature visual moment per page** (usually the hero), everything else quiet and disciplined.
2. **Editorial typography** - huge display headlines, tight tracking, short copy, generous whitespace.
3. **Layered depth** - soft gradients, grain, glass, floating product imagery with real shadows.
4. **Motion with intent** - entrance reveals, hover micro-interactions, parallax, page transitions;
   never random movement. Motion is *slow and ambient* in backgrounds, *fast and snappy* in UI.
5. **Multi-color gradient language** used as accent (aurora/mesh gradients), not everywhere.
6. **Product-first cards** - image zoom, quick actions, price hierarchy, stock/discount chips.
7. **Fluid layouts** - rails, sticky buy boxes, horizontal scroll with snap, responsive type via `clamp()`.
8. **Perceived speed** - skeleton states, optimistic UI, smooth transitions between pages.
9. **Accessibility as a feature** - reduced-motion paths, focus states, contrast, keyboard support.
10. **Progressive enhancement** - the newest platform features (View Transitions, scroll timelines)
    gracefully degrade; the site works without them.

---

## 1. Goals and non-goals

### Goals
- A cohesive **design system v2**: tokens, gradients, type scale, elevation, motion tokens.
- A **motion system** ("frame-motion style") built from CSS + a small vanilla JS engine.
- Redesigned **storefront** (home, catalog, product detail, cart, checkout, confirmation,
  account, orders, auth) and **admin dashboard**.
- Animated **hero** with aurora gradient, grain, floating product collage, parallax and stagger.
- **Page transitions** between pages (View Transitions API, progressive enhancement).
- **Micro-interactions** everywhere: buttons, cards, filters, cart, toasts, quantity steppers.
- **Multiple-color gradient** language: aurora mesh, sunset, mint, violet, amber - used with taste.
- Keep it **fast, accessible, offline-tolerant, and test-safe**.

### Non-goals
- No framework migration, no Tailwind, no React, no build step.
- No new Python/JS runtime dependencies (Chart.js stays as the only vendor lib).
- No backend behavior changes (HTML structure may change, view context stays the same).
- No real payment/checkout logic changes.

### Hard constraints
- Keep existing static asset filenames (`main.css`, `components.css`, `store.css`, `auth.css`,
  `dashboard.css`, `main.js`, `cart.js`, `product.js`, `dashboard.js`) - tests check static assets
  and templates. New files are additive (`motion.css`, `motion.js`).
- `python manage.py test` must stay green after every phase.
- `prefers-reduced-motion: reduce` must disable all non-essential motion.
- Works offline with system-font fallback (Google Fonts stay progressive).
- 320px to 1440px+ responsive, keyboard accessible.

---

## 2. Design direction

**"Aurora commerce"** - a warm, premium storefront where a deep-ink hero with a living aurora
gradient meets a bright, airy catalog. Think Awwwards-level polish with real shopping usability.

Mood keywords: *luminous, confident, tactile, editorial, fluid.*

Color story:
- Keep the brand DNA (ink navy + sun yellow) as the anchor identity.
- Add a **multi-stop aurora gradient**: indigo `#5b5bf5` -> violet `#a855f7` -> coral `#ff6b6b`
  -> amber `#ffb81c` -> mint `#2dd4a7`.
- Introduce **OKLCH-friendly neutrals** (warm-tinted paper, cool ink) and a soft "surface" scale.
- Gradients appear as: hero aurora, section glow blobs, card hover borders, deal band, CTA shine,
  dashboard chart accents - never as text backgrounds for long text.

Typography:
- Keep **Bricolage Grotesque** (display) + **DM Sans** (body) - good pairing, already loaded.
- Add weight/optical-size usage discipline: display 700-800 with `letter-spacing: -.03em`,
  body 400-600, small caps labels with `.12em` tracking.
- Fluid scale via `clamp()` for every heading level.

Layout:
- 12-column mental grid, max width 1280px, generous section rhythm (96-140px desktop).
- Asymmetric hero (text left, floating collage right), editorial section headers with index numbers.

---

## 3. Design system (tokens)

New/updated custom properties in `main.css`:

```
/* brand */
--ink, --ink-2, --muted, --line, --paper, --surface
--sun, --sun-dark, --sun-soft
--aurora-1..5  (indigo, violet, coral, amber, mint)
--sky, --rose, --mint, --violet (kept)

/* gradients */
--grad-aurora: linear-gradient(120deg, var(--aurora-1), var(--aurora-2) 35%, var(--aurora-3) 65%, var(--aurora-4));
--grad-sunset: linear-gradient(135deg, #ff9f1a, #ff6b6b 55%, #a855f7);
--grad-mint:   linear-gradient(135deg, #2dd4a7, #5b5bf5);
--grad-ink:    linear-gradient(160deg, #0b1b33, #16264a 55%, #221a4a);
--grad-glass:  linear-gradient(135deg, rgba(255,255,255,.7), rgba(255,255,255,.25));

/* type */
--fs-display: clamp(3rem, 7vw, 5.5rem);
--fs-h1: clamp(2rem, 4vw, 3rem);
--fs-h2: clamp(1.5rem, 2.6vw, 2.2rem);
--fs-body, --fs-small, --fs-micro

/* spacing & radius - keep existing scale, add --r-xl: 28px */

/* elevation */
--shadow-1..4 (soft, layered, colored shadows: rgba(11,27,51,.08) + brand tint)

/* motion */
--dur-1: 120ms;  --dur-2: 200ms;  --dur-3: 320ms;
--dur-4: 520ms;  --dur-5: 800ms;  --dur-ambient: 14s;
--ease-out: cubic-bezier(.16, 1, .3, 1);        /* expo out */
--ease-in-out: cubic-bezier(.65, 0, .35, 1);
--ease-spring: cubic-bezier(.34, 1.56, .64, 1); /* overshoot */
```

---

## 4. Motion system ("frame motion, vanilla")

### 4.1 Principles
- Purposeful, fast in UI (120-320ms), slow and ambient in backgrounds (8-20s loops).
- Animate only `transform`, `opacity`, `filter`, `clip-path` (compositor-friendly).
- Every motion has a **reduced-motion off-switch**.
- Content is never hidden by motion - reveals start visible if JS fails (`html.no-js` fallback).

### 4.2 CSS motion primitives (`static/css/motion.css`)
- Keyframes: `fade-up`, `fade-in`, `scale-in`, `slide-in-left/right`, `blur-in`, `float`,
  `aurora-drift`, `shine`, `marquee`, `pulse-ring`, `pop`, `shake`, `shimmer` (skeletons),
  `gradient-pan`, `ticker`.
- Utility classes: `.reveal`, `.reveal-up`, `.reveal-scale`, `.stagger > *`,
  `.hover-lift`, `.hover-glow`, `.gradient-text`, `.grain`, `.glass`.
- Scroll-driven CSS (progressive): `animation-timeline: view()` for section reveals where
  supported; IntersectionObserver is the universal fallback.
- `@view-transition { navigation: auto; }` + named transitions for hero/product images.
- `@media (prefers-reduced-motion: reduce)` kills all of the above.

### 4.3 JS motion engine (`static/js/motion.js`, ~200 lines, no dependencies)
- `NM.motion.reveal()` - IntersectionObserver adds `.is-in` with `--i` stagger index.
- `NM.motion.parallax()` - `data-parallax="0.2"` elements translate on scroll (rAF-throttled).
- `NM.motion.tilt()` - pointer-based 3D tilt on cards (`data-tilt`), max 6deg.
- `NM.motion.magnetic()` - CTA buttons nudge toward cursor (`data-magnetic`).
- `NM.motion.countUp()` - animated numbers for stats/dashboard (`data-count`).
- `NM.motion.heroAurora()` - canvas-free: CSS blobs + pointer parallax on the hero collage.
- `NM.motion.marquee()` - pause on hover/focus, respects reduced motion.
- `NM.motion.scrollProgress()` - thin gradient progress bar at top.
- `NM.motion.headerState()` - sticky header shrink/glass on scroll.
- `NM.motion.pageReveal()` - `pagereveal`/`pageswap` hooks for View Transitions.
- All disabled under `prefers-reduced-motion` and on touch where appropriate.

---

## 5. Component plan

| Component | Upgrade |
|---|---|
| Announcement bar | Animated gradient pan, ticker of offers |
| Header | Glass blur on scroll, shrink, underline slide on nav, animated cart badge (pop), search with focus glow + suggestions style |
| Buttons | Gradient primary with shine sweep, spring press, magnetic option, loading spinner polish |
| Product card | Image zoom + gradient veil, quick-add reveal, discount chip with gradient, hover lift + colored shadow, rating stars |
| Category tile | Image scale, gradient overlay, arrow slide, staggered entrance |
| Toast | Slide+fade in, progress ring, auto-dismiss animation |
| Forms | Floating labels option, focus glow, error shake, success check |
| Chips/filters | Active gradient chip, smooth filter panel collapse |
| Pagination | Animated active pill |
| Footer | Gradient top border, newsletter input with glow, social icon hover, big brand wordmark |
| Tables (dashboard) | Hover row highlight, sticky header, zebra via color-mix |
| Charts | Theme colors, gradient fills, animated draw-in |
| Modals/dropdowns | Scale+fade with transform-origin, backdrop blur |

---

## 6. Page-by-page plan

### 6.1 Home (`store/home.html`)
1. **Hero**: deep ink + animated aurora blobs + grain; display headline with word-stagger reveal;
   CTA row (gradient primary + ghost); trust points; floating product collage with parallax/tilt,
   price tags; scroll cue. On mobile the collage becomes a horizontal snap strip.
2. **Benefits**: infinite marquee strip (icon + text), pauses on hover.
3. **Categories**: 6 tiles, staggered reveal, gradient hover veil, index numbers.
4. **Trending**: horizontal rail with snap + arrow controls on desktop, grid fallback.
5. **Offer band**: full-bleed gradient panel (sunset) with animated shine + product cards.
6. **Best sellers / New arrivals**: rails with section header (index number, "see all" arrow slide).
7. **Closing CTA**: newsletter/join band with aurora glow.

### 6.2 Catalog (`store/product_list.html`, `store/category_list.html`)
- Editorial page header with breadcrumb and gradient underline.
- Sticky filter card with collapsible groups; active chips gradient; price inputs with focus glow.
- Grid with staggered card entrance; toolbar sort select animated; skeleton placeholders on slow loads.
- Empty state with illustration + CTA.

### 6.3 Product detail (`store/product_detail.html`)
- Two-column sticky layout; gallery stage with hover zoom, thumbnail rail with active glow.
- Price block with discount chip; stock indicator (animated dot); quantity stepper with spring.
- Add-to-cart button: success morph (spinner -> checkmark -> "Added").
- Accordion for description/meta; related products rail.

### 6.4 Cart (`cart/cart.html`)
- Row removal collapse animation; quantity stepper; line-total number flip.
- Free-shipping progress bar with gradient fill and label.
- Sticky summary with total count-up; checkout CTA with shine.

### 6.5 Checkout + confirmation (`checkout/*`)
- Step indicator (Cart -> Details -> Payment) with animated connector.
- Saved address chips; payment option cards with selection glow.
- Order summary sticky; place-order button with loading state.
- Confirmation: animated tick (draw SVG), confetti-lite gradient burst, order number pill.

### 6.6 Auth (`accounts/auth_base.html`, login, register)
- Split screen: left = animated aurora panel with brand statement + floating shapes;
  right = clean form card with floating labels, password reveal, error shake.
- Mobile: gradient header collapses to compact band.

### 6.7 Account & orders (`accounts/*`, `orders/*`)
- Side nav with sliding active indicator; address cards with hover; order cards with
  status progress (animated), thumbnails, expandable details.

### 6.8 Admin dashboard (`dashboard/*`)
- Sidebar with gradient active pill; KPI cards with count-up and sparkline accents;
  chart theming; tables with hover; forms with consistent fields; responsive data cards.

### 6.9 Error pages (`errors/*`)
- Big gradient 404/500 numerals, floating shapes, CTA home button.

---

## 7. Technical implementation

### Files touched
```
static/css/main.css        tokens, reset, typography, buttons, forms
static/css/components.css  header, footer, cards, chips, toast, badges
static/css/store.css       storefront sections and pages
static/css/auth.css        auth split-screen
static/css/dashboard.css   admin
static/css/motion.css      NEW - keyframes, utilities, reduced motion
static/js/motion.js        NEW - motion engine
static/js/main.js          header scroll state, toast polish
templates/base.html        include motion.css/js, view-transition meta
templates/includes/*       header, footer, product_card, pagination, messages
templates/store/*          home, list, detail, categories
templates/cart|checkout|orders|accounts|dashboard|errors/*
```

### Progressive enhancement strategy
1. Server-rendered HTML works with zero JS (forms, links, cart fallback).
2. CSS adds polish; `@supports` gates the newest effects.
3. `motion.js` adds behavior only if `matchMedia('(prefers-reduced-motion: reduce)')` is false.
4. View Transitions: opt-in via CSS; browsers without support navigate normally.
5. Scroll-driven CSS animations: feature-detected with `@supports (animation-timeline: view())`;
   IntersectionObserver covers the rest.

### Performance budget
- CSS growth <= 35 KB minified total across files.
- JS growth <= 10 KB (motion.js).
- Only compositor-friendly properties animated; no layout thrash; rAF throttling.
- Lazy images kept; hero image `fetchpriority=high` kept.
- No new network requests beyond motion.css/motion.js (same-origin, cacheable).

---

## 8. Accessibility & QA

- `prefers-reduced-motion`: every animation disabled or reduced to opacity-only.
- Focus-visible rings kept and restyled (gradient ring via box-shadow).
- Contrast: all text >= 4.5:1 on its background (verify gradient surfaces).
- Keyboard: dropdowns, toggles, gallery thumbnails, filters all operable.
- Screen readers: decorative motion layers `aria-hidden`, icons keep labels.
- Responsive checks: 320, 375, 414, 768, 1024, 1280, 1440+.
- `python manage.py check` + `python manage.py test` after each phase.
- Manual Lighthouse run: Performance >= 90, Accessibility >= 95, Best Practices >= 95.

---

## 9. Phases (each phase = one reviewable increment)

| Phase | Scope | Deliverable |
|---|---|---|
| 0. Baseline | Run the site, capture current screenshots, run tests | Green baseline |
| 1. Foundations | Tokens v2, typography scale, gradient/elevation/motion tokens in `main.css` | Design system v2 |
| 2. Motion engine | `motion.css` + `motion.js` primitives, reduced-motion plumbing, view transitions | Motion toolkit |
| 3. Shell | Header (glass/shrink), nav underline, footer, toasts, scroll progress | Site chrome |
| 4. Home | Hero aurora + collage, marquee benefits, categories, rails, offer band, closing CTA | Flagship page |
| 5. Catalog | Listing + category pages, filters, chips, skeleton/empty states | Shopping |
| 6. Product detail | Gallery zoom, buy box, stepper, add-to-cart morph, related rail | Conversion page |
| 7. Cart & checkout | Rows, summary, progress bar, steps, payment options, confirmation burst | Purchase flow |
| 8. Auth | Split-screen aurora auth pages | Login/register |
| 9. Account & orders | Side nav, addresses, order progress | Post-purchase |
| 10. Dashboard | KPIs, charts, tables, forms | Admin |
| 11. Errors & polish | 403/404/500, skeletons, final motion polish | Complete |
| 12. QA | Tests, Lighthouse, responsive matrix, reduced motion, cross-browser | Sign-off |

---

## 10. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Template/static asset tests break | Keep filenames and `{% static %}` paths; additive new files only; run tests every phase |
| Motion hurts performance | Compositor-only props; rAF; motion budget; measure with DevTools |
| Accessibility regressions | Reduced-motion path, contrast checks, keyboard pass each phase |
| Gradient overload ("too much") | One signature gradient moment per page; neutrals carry the rest |
| Offline fonts | System fallback stack preserved; no layout shift via `font-display: swap` |
| Browser support | `@supports` gating; IntersectionObserver fallback; no feature is required |

---

## 11. Acceptance criteria (definition of "world-class" here)

- Every page has one memorable moment and zero broken states.
- Motion feels cohesive (same easing/duration language across the site).
- The site still passes all 170 tests and remains keyboard/reduced-motion friendly.
- Lighthouse scores meet the targets above.
- The redesign works from 320px to 1440px+ without overflow.
- No new dependencies, no build step, everything runs with `python manage.py runserver`.
