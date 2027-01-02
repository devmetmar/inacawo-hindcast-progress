# Design direction

Direction for the dashboard, chosen by the project owner on 30 December 2026: the day map.

Reading this as: a status page for managers and the modelling team, in the style of an ocean day chart.
Dial: ENERGY 2 / RHYTHM 2 / MOTION 1.

## Identity

The hindcast is a count of days: one model day after another, 2015 to 2026. The page shows exactly that. One row is one year, the row fills with sea colour as days are simulated, and one coral mark shows the day being simulated now.

The day strip is the motif. It appears as the map on Progress, and as the lanes and output rows on Status.

The BMKG emblem sits before the name in the header. It comes from the InaCAWO training slides (`dashboard/public/assets/bmkg.png`).

## Shape and type

After sonora.tech, at the owner's request: square corners, thin firm outlines, no fills or shadows, serif headings and monospace figures. Its colours, logo and textures are not used; the ocean palette stays.

## Pages

| Page | Reader | Question it answers |
|---|---|---|
| Progress | Managers, partners | When will it finish, and how far is it? |
| Status | Modelling team | Is the pipeline moving, and where is it stuck? |

## Decisions and reasons

| Decision | Reason |
|---|---|
| The page title is the forecast, as a sentence | It is the answer most readers came for |
| Every year keeps its own row, also the empty ones | The empty rows show how much work is left |
| Sea green for finished days | The product is an ocean and weather simulation, and one hue is enough for "done" |
| Sand for partial or in preparation | It must differ from done without looking like an error |
| Coral only for the current day, a late forecast, and faults | It is the one accent and means "look here" |
| Running is shown in plain ink, not colour | It is the normal state |
| Neuton headings, IBM Plex Mono figures, system text | Owner asked for the sonora.tech type and sharp shapes, with the ocean colours kept. Both fonts are open licensed and served from this site |
| Status words sit in small square-cornered labels, on Status only | The team scans for them; managers get plain words |
| Issues are on Status only | Owner's choice: Progress stays on the forecast and the map |
| A sun or moon symbol switches the theme | It shows the theme you get; the button has a spoken name and a tooltip |
| The menu stays at the top while scrolling | Owner's choice. On phones only the menu row stays, so content keeps the screen |
| Cards have a firm square outline and no fill; colour is on letters and numbers only. The key-number cards are short | Owner's choice. Data bars and rings keep their fill, because the fill is the value |
| The light theme is pure white with neutral greys, and no colour blending | Owner's choice. Colour is kept for state only; bars and rings use hard edges |
| The live label is small; on phones it sits by the theme button | It must not outweigh the menu. Its colour stays, owner's choice |
| On phones the section links sit behind a three-bar button beside the menu | Owner's choice. The content starts higher and the list is reachable from anywhere |
| Runtime history is chosen by month, year or date range in one row of lists, with arrows to step; a click on a bar opens that day | Owner asked for calendar selection, day detail and compact filters |
| Runtime history is one card per step with a bar per day, open by default | Compact, and each step keeps its own scale. Sand marks a slow day |
| To do and issues starts closed; its bar counts the items and the high priority ones | Owner's choice |
| Pipeline and running jobs are compact; other years and long job lists scroll | Owner asked for a shorter top block |
| Light by default, with a dark switch | Owner's choice. Light suits meetings and printing; dark is there for reading next to terminals |
| One looping motion: the heartbeat on the NEAR REALTIME dot. A still coral dot marks a step with running jobs | Owner's choice, kept over the anti-slop rule against endless pulses. The dot shows only while the data is under 90 minutes old, and stays still for reduced motion |
| The colour in bars, rings and heat cells fills up when it scrolls into view; grey tracks stay still. No replay on screen after the automatic reload | Owner asked for a filling animation. Off for reduced motion and print |
| Status opens with four rings (the steps), day lanes for the running year, a table of percentages for the others | Owner asked for a picture of progress across download, prep, model run and post-processing |
| On wide screens the Status columns end on the same line; running jobs scroll inside theirs | Owner's choice. The job list changes length, the page layout should not |
| Each running step says what it does and, where it can be counted, how far it is | A job name alone tells a reader nothing |

## Colour

Tokens live in `dashboard/style.css`. Both themes must pass WCAG AA; `tests/test_design_contrast.py` checks the pairs.

## Words

Plain English, short sentences. "Simulated" means the output files exist, never that they are verified or accepted.
