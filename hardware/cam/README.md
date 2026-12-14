# CAM handoff · revision 0.1

| File | CircuitPro PM layer |
| --- | --- |
| transistor-switch-B_Cu.gbl | Bottom copper / BottomLayer |
| transistor-switch-Edge_Cuts.gm1 | Board outline / BoardOutline |
| transistor-switch.drl | Unplated drill / DrillUnplated |

KiCad calls the component holes plated through holes because the library footprints use standard through-hole pads. On single-sided stock the physical holes are drilled without plating. Import this one combined Excellon file as unplated component drills. Hole count is 15. Diameters and counts are 0.80 mm × 9, 0.90 mm × 2, 1.00 mm × 2, and 1.30 mm × 2.

Gerbers use the absolute board origin and RS-274X format. Excellon uses metric decimal coordinates with the same origin and no extra mirroring. In Gerber Viewer, overlay the bottom copper, outline and drill files. Verify the 40 × 32 mm outline, pin 1, component polarity and every hit centered on a pad. In CircuitPro PM confirm all geometry stays registered through the bottom-side orientation step. Compare both physical faces with the illustrated drawings. Ask the operator to verify the installed single-sided template, import layer names, tool availability and process plan. Check the measured component leads before selecting drills.

These files are for CAM review. Generate toolpaths with the trained operator after the scrap test and setup checks. The board has no solder mask or printed legend in the milling process. Use the component drawing when assembling it.
