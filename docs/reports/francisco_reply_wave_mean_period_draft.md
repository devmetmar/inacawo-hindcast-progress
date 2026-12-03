# Draft reply to F. Dos Santos — wave mean period (send after operator review)

Subject: Re: Hindcast differences and `sea_surface_wave_mean_period` in the ft2 build

Hello Francisco,

Thank you for the detailed explanation and for sharing the manual (rev01)
and the template files.

On the differences between our ft2 results and the CLS hindcast: understood.
The pattern you describe matches what we see in our own comparison for
1–7 January 2015 — identical at the first hour from the copied restart,
then a near-zero bias with RMSE growing and stabilising, and correlation
remaining high. We have recorded this as expected floating-point behaviour
following the HPC upgrade, and we are not treating it as a configuration
error on our side.

On the missing variable: you were right, and we found the full picture on
our side. Our ft2 source did not have the section 2.2 workaround, and our
ROMS template also had `Hout(idWpbt) == F`, so `Pwave_bot` never reached
the history files and the variable could not be recovered in
postprocessing. We have now applied the workaround as described in the
manual:

- In the SWAN–ROMS coupling (`SWAN/Src/swanout1.F`, two places, and
  `SWAN/Src/waves_coupler.F`), TM01 (variable 11) is routed through the
  TMBOT channel so ROMS receives it as `Pwave_bot`. We verified our patched
  files are identical to the copies in the `cawohdcst` account, and we
  applied the patch to both of our build variants (ramp-tides first day
  and no-ramp continuing days, same source tree as in your section 5.1).
- `Hout(idWpbt) == T` in our `roms.in` templates, and
  `reset_simulation_start = .true.` added to the continuing-day WRF
  namelist, following the templates you sent. Our `swan.in` template was
  already functionally identical to yours, so no change was needed there.
- COAWST recompiled, and our ocean-2D postprocessing now maps `Pwave_bot`
  to `sea_surface_wave_mean_period` with the same CF attributes as your
  delivery (`var_desc` noting it comes from `Pwave_bot` / SWAN TM01).

We validated this on one continuing day (30 June 2015, rerun with the new
binary): the history files now contain `Pwave_bot` (coupling log range
0–12 s), the postprocessed ocean-2D file contains
`sea_surface_wave_mean_period`, TM01 stays below the peak period at
>99% of points (mean ratio ~0.77), and the domain distribution is close
to ERA5 mean wave period for the same day (means 5.9 s vs 6.9 s). All
other variables match our previous run of the same day to floating-point
level at the first hour, with the same slowly growing, bias-free
divergence afterwards that you described.

Two points we would like to confirm with you when convenient:

1. Our ft2 January–June 2015 runs were produced before this fix, so they
   do not contain the variable and cannot be backfilled. Before we decide
   on rerunning that period, is there any additional consideration from
   your side (for example, delivery priority for those months)?
2. Our ocean-2D postprocessing currently writes 8 files per day
   (3-hourly), while your delivery has 24 hourly files. Should the BMKG
   delivery follow the hourly cadence?

We also noticed from here that the earlier years (2002–2012) of
`postprocessed/ocean2d_with_tm01` were not visible under the `cawohdcst`
scratch when we last checked, while 2013 onwards are. If we need those
years as a validation reference, could you confirm where they currently
reside?

Thank you again for the manual and the templates — they made the fix
straightforward to verify line by line.

Best regards,
Tyo
(on behalf of the cawohdcst_ft2 team)
