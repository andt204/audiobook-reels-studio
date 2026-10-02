---
name: Audiobook Reels Studio
colors:
  surface: '#f8f9ff'
  surface-dim: '#cbdbf5'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dce9ff'
  surface-container-highest: '#d3e4fe'
  on-surface: '#0b1c30'
  on-surface-variant: '#464555'
  inverse-surface: '#213145'
  inverse-on-surface: '#eaf1ff'
  outline: '#777587'
  outline-variant: '#c7c4d8'
  surface-tint: '#4d44e3'
  primary: '#3525cd'
  on-primary: '#ffffff'
  primary-container: '#4f46e5'
  on-primary-container: '#dad7ff'
  inverse-primary: '#c3c0ff'
  secondary: '#006a61'
  on-secondary: '#ffffff'
  secondary-container: '#86f2e4'
  on-secondary-container: '#006f66'
  tertiary: '#950029'
  on-tertiary: '#ffffff'
  tertiary-container: '#c20038'
  on-tertiary-container: '#ffd0d2'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#e2dfff'
  primary-fixed-dim: '#c3c0ff'
  on-primary-fixed: '#0f0069'
  on-primary-fixed-variant: '#3323cc'
  secondary-fixed: '#89f5e7'
  secondary-fixed-dim: '#6bd8cb'
  on-secondary-fixed: '#00201d'
  on-secondary-fixed-variant: '#005049'
  tertiary-fixed: '#ffdada'
  tertiary-fixed-dim: '#ffb3b6'
  on-tertiary-fixed: '#40000c'
  on-tertiary-fixed-variant: '#920028'
  background: '#f8f9ff'
  on-background: '#0b1c30'
  surface-variant: '#d3e4fe'
typography:
  headline-xl:
    fontFamily: Inter
    fontSize: 28px
    fontWeight: '700'
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 22px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 22px
    letterSpacing: -0.005em
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: 0em
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0em
  label-lg:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.01em
  label-md:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.02em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.5rem
  margin: 2rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
---

## Brand & Style

This design system targets high-efficiency editorial operations, content moderation, and automated media publishing. It is tailored for digital creators, social media managers, and studio teams in Vietnam managing high-volume AI-generated video workflows. 

The aesthetic is crisp, utilitarian minimalism infused with modern software craftsmanship:
- **Tone:** Focused, calm, objective, and frictionless.
- **Visual Personality:** Soft neutral canvases, high-legibility typographic hierarchies, ultra-refined borders, and deliberate micro-interactions.
- **Workflow Priority:** Fast cognitive processing for binary approve/reject choices on vertical video shorts (Instagram Reels & Facebook Reels). Visual noise is eliminated; state indicators and media previews take center stage.

## Colors

The palette is engineered around visual calm and precise status communication. It uses a high-key off-white foundation paired with an authoritative indigo primary accent and functional semantic indicators.

### Surface & Neutral Architecture
- **Canvas Base:** `#F8FAFC` (Slate 50) creates an easy-on-the-eyes, glare-free background.
- **Surface Elevation (Cards, Drawers, Modals):** `#FFFFFF` pure white surfaces define elevation through clean separation.
- **Border Subtle:** `#E2E8F0` (Slate 200) for structural lines, dividers, and card perimeters.
- **Text Primary:** `#0F172A` (Slate 900) provides decisive contrast for Vietnamese diacritics.
- **Text Secondary:** `#475569` (Slate 600) for descriptions, column labels, and metadata.
- **Text Muted:** `#94A3B8` (Slate 400) for disabled states, placeholders, and hotkey hints.

### Primary Accents
- **Primary Base:** `#4F46E5` (Indigo 600) for hero calls-to-action, selected tab markers, and focused active rings.
- **Primary Hover/Active:** `#4338CA` (Indigo 700).
- **Primary Tint / Soft Surface:** `#EEF2FF` (Indigo 50) for approved states, active filter chips, and primary subtle backgrounds.

### Semantic & Workflow Accents
- **Approved / Selected:** `#4F46E5` text on `#EEF2FF` surface with `#C7D2FE` border.
- **Active / Published / Live Session:** `#059669` (Emerald 600) text on `#ECFDF5` surface with `#A7F3D0` border.
- **Pending / Rendering / Queued:** `#D97706` (Amber 600) text on `#FFFBEB` surface with `#FDE68A` border.
- **Failed / Error / Expired Cookie:** `#E11D48` (Rose 600) text on `#FFF1F2` surface with `#FECDD3` border.

## Typography

The typography uses Inter across all roles to ensure maximum readability of Vietnamese tone marks and diacritical accents (`dau`, `mu`, `moc`).

### Rules for Typography Application
- **Headline XL & LG:** Reserved for top-level view titles (e.g., "Kiểm duyệt video Reels", "Cấu hình tài khoản") and drawer master headers.
- **Body MD:** The default application font for transcript reviews, caption outputs, script excerpts, and general table cell data.
- **Label Scales:** Used strictly for button actions, interactive badge pills, table headers, and keyboard shortcut breadcrumbs (`Shift + A`, `Space`).
- **Tabular Figures:** All numeric displays (timestamps, video durations, queue counters, view projections) must implement `font-variant-numeric: tabular-nums` to maintain aligned columns in data tables.

## Layout & Spacing

The layout is built for desktop-first admin efficiency, optimized for a 1440px viewport while fluidly scaling down to 1280px and up to 1920px ultra-wide workstations.

### Grid & Canvas Structure
- **Global Structure:** A fixed left-hand navigation sidebar (260px width, non-collapsible or collapsible to 72px icon-only), an expansive primary content region, and an optional 420px contextual review drawer pinned to the right edge.
- **Gutter & Rhythm:** 24px (`1.5rem`) gutter rhythm between content panels and multi-column review split-screens.
- **Canvas Margins:** 32px (`2rem`) padding enclosing main dashboard views to preserve visual balance.
- **Review Grid Mode:** When reviewing vertical 9:16 reels, a 4-column card grid is employed at 1440px desktop, reflowing to 3-column at 1280px and 5-column at 1920px.

## Elevation & Depth

This design system avoids heavy drop shadows and faux 3D extrusions, relying instead on clean white planar layers bounded by hairline borders.

### Elevation Hierarchy
- **Level 0 (Base Canvas):** `#F8FAFC`. Completely flat.
- **Level 1 (Card & Content Blocks):** `#FFFFFF` surface enclosed by a 1px border of `#E2E8F0`. Shadow is a subtle ambient bloom: `0 1px 3px 0 rgba(15, 23, 42, 0.04), 0 1px 2px -1px rgba(15, 23, 42, 0.02)`.
- **Level 2 (Interactive Floating Elements, Dropdowns, Popovers):** `#FFFFFF` surface with `1px solid #E2E8F0` and shadow: `0 10px 15px -3px rgba(15, 23, 42, 0.08), 0 4px 6px -4px rgba(15, 23, 42, 0.04)`.
- **Level 3 (Inspection Drawers & Review Modals):** `#FFFFFF` surface with a subtle left or omnidirectional shadow: `0 20px 25px -5px rgba(15, 23, 42, 0.1), 0 8px 10px -6px rgba(15, 23, 42, 0.04)`. Overlays use `#0F172A` at 20% opacity.

## Shapes

The interface balances sharp precision with rounded components to maintain a modern, friendly SaaS aesthetic.

- **Standard Cards & Review Tiles:** 12px (`rounded-xl` equivalent in a 0.5rem root basis) on all perimeter corners to soften video containment frames.
- **Buttons & Input Controls:** 8px (`rounded-md` to `rounded-lg`) for a defined tactile edge.
- **Status Badges & Pills:** 9999px (full pill) for visual contrast against geometric media cards and table rows.
- **Video Previews (9:16 Aspect Ratio):** Nested 8px radius within 12px container cards to ensure consistent border-gap geometry.

## Components

### 1. Action Buttons (Approval Controls)
- **Approve Button (Primary):** Solid Indigo background (`#4F46E5`), white text, 8px radius, subtle hover scale (`#4338CA`), keyboard hint badge displayed inside button right-aligned (`[A]`).
- **Reject Button (Destructive Subtle):** `#FFF1F2` surface, `#E11D48` text, 1px `#FECDD3` border. On hover: `#FEE2E2`. Keyboard hint (`[R]`).
- **Secondary / Ghost Button:** White surface, `#E2E8F0` border, `#0F172A` text, hover `#F1F5F9`.

### 2. Status Pills & Badges
- Displayed with height 24px, full pill shape (`rounded-full`), font size 11px/12px bold, padding `2px 10px`.
- **Hoạt động / Đã đăng (Live/Published):** Emerald text `#047857`, emerald bg `#ECFDF5`, border `#A7F3D0`. Includes a 6px pulsing green dot.
- **Chờ duyệt / Đang tạo (Pending/Rendering):** Amber text `#B45309`, amber bg `#FFFBEB`, border `#FDE68A`.
- **Lỗi Cookie / Thất bại (Error/Expired):** Rose text `#BE123C`, rose bg `#FFF1F2`, border `#FECDD3`.
- **Đã duyệt (Approved):** Indigo text `#4338CA`, indigo bg `#EEF2FF`, border `#C7D2FE`.

### 3. Video Review Cards
- 9:16 vertical player enclosure with hover-to-play thumbnail preview, top-right duration badge (dark translucent `#0F172A`/80), and bottom-docked quick-action bar (Approve, Reject, Inspect).
- Card container features an active border state: changes to 2px solid `#4F46E5` when selected for batch action.

### 4. Data Tables
- Crisp, low-height rows (48px) with subtle border-bottom (`#F1F5F9`).
- Header row fixed with uppercase labels (`label-sm`), background `#F8FAFC`, text `#64748B`.
- Row hover reveals instant inline actions: "Xem trước", "Duyệt nhanh", "Tải về".

### 5. Review Drawer (Inspection Panel)
- Slides in from right margin (440px fixed width).
- Contains high-resolution vertical video player, waveform audio scrubber for audiobook voiceover, full transcription text with inline edit capability, and target social account selector (Instagram vs. Facebook Page).

### 6. Unobtrusive Toasts
- Floating notifications anchored bottom-right, offset 24px.
- Compact white card (`1px solid #E2E8F0`), high-contrast icon, brief message ("Đã phê duyệt 12 video vào hàng đợi đăng"), and an immediate inline "Hoàn tác" (Undo) action.