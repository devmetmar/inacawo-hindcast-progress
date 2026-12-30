# Design direction

Direction for the dashboard, chosen by the project owner on 30 December 2026: the day map.

Reading this as: a status page for managers and the modelling team, in the style of an ocean day chart.
Dial: ENERGY 2 / RHYTHM 2 / MOTION 1.

## Identity

The hindcast is a count of days: one model day after another, 2015 to 2026. The page shows exactly that. One row is one year, the row fills with sea colour as days are simulated, and one coral mark shows the day being simulated now.

The day strip is the motif. It appears as the map on Progress, as the output rows on Status, and as the fill behind the counts in the input table.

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
| System typeface with equal-width digits | Counts line up, and no font is loaded from another company |
| Status words sit in small square-cornered labels, on Status only | The team scans for them; managers get plain words |
| Issues are on Status only | Owner's choice: Progress stays on the forecast and the map |
| A sun or moon symbol switches the theme | It shows the theme you get; the button has a spoken name and a tooltip |
| The menu stays at the top while scrolling | Owner's choice. On phones only the menu row stays, so content keeps the screen |
| No cards and no shadows | Rows and space group the content; nothing needs to float |
| Dark by default, with a light switch | Owner's choice. The page is watched next to terminals; light suits printing and meetings |
| One animation: the pulsing REALTIME dot beside "Pipeline status" | Owner's choice. It shows only while the data is under 90 minutes old, and stays still for reduced motion |

## Colour

Tokens live in `dashboard/style.css`. Both themes must pass WCAG AA; `tests/test_design_contrast.py` checks the pairs.

## Words

Plain English, short sentences. "Simulated" means the output files exist, never that they are verified or accepted.
