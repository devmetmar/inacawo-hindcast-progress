# Draft reply to F. Dos Santos (short)

**Status:** Ready for operator review before send  
**Date of draft:** 2026-12-08

---

Subject: Re: Hindcast differences and `sea_surface_wave_mean_period` in the ft2 build

Hi Francisco,

Thank you for your assistance.

We applied the workaround on ft2, recompiled COAWST, and reran February
2015. The patched run now outputs `Pwave_bot` in the history files and
`sea_surface_wave_mean_period` in ocean2d, as in your delivery.

However, we noticed that the CLS postprocessed ocean2d is missing
`wind_sea_wlen` and `prim_swell_wlen`, even though the raw history has
`WlPT01`/`WlPT02`. In the CLS postprocess remap, the keys look mistyped
as `W1PT01`/`W1PT02` (digit “1”) instead of `WlPT01`/`WlPT02` (letter
“l”), so those fields are never written. ft2 maps `WlPT*` and therefore
includes them. Was this intentional?

Best regards,  
Tyo
