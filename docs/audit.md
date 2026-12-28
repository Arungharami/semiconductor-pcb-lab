# FAU Semiconductor Virtual PCB Laboratory

Professor María Mercedes Larrondo-Petrie, Ph.D. · Faculty Advisor and Project Lead  
Arun Kumar Gharami · Ph.D. Researcher and Platform Developer  
Florida Atlantic University · College of Engineering and Computer Science · Department of Electrical Engineering and Computer Science

## Scope

The baseline at 56658a4 included 40 routed kits, 260 manual pages, a static Python catalog, a canvas explorer and an eight-step checklist. Students had to match component references across separate files and could lose placement edits on reload. The old viewer had no synchronized electrical drawing, no 3D orbit, no probe exercises and no individual archive-entry downloads. The release retains the static architecture and makes each project the center of the lesson.

## Engineering findings

- The original NE555 C3 supply pad was about 41.18 mm from pin 8. C3 now connects directly to U1.8 by 5.715 mm of back copper. The front return from C3.2 to U1.1 runs about 15.84 mm. Check both top joints on an unplated prototype. C1 connects to TRIG and THRES, R1 and R2 meet DISCH, and C2 bypasses CTRL. R1 = 10 kΩ, R2 = 68 kΩ and C1 = 10 µF imply about 0.99 Hz and 53.4% high under the ideal astable approximation. Actual frequency depends on component tolerance and the device.
- Seven IC layouts received revised placement and routing. Shorter bypass spacing does not establish noise performance. The ledger gives physical review points for all 40 designs, nominal rings, dimensions via the manuals, route lengths and top-contact access.
- Exact duplicate and negligible segments were removed. A second pass split collinear tracks at shared endpoints on 22 layouts to remove partially duplicated copper. Re-exported CAM and CAD comparisons check the rectangular outline, metric drill positions and diameters, active layers and presence of each centerline. The check does not simulate the isolation tool or measure the physical annulus.
- KiCad reports zero electrical rule errors, zero board violations, zero unconnected pads and zero schematic parity errors for distributed boards. The four isolated-pin label warnings below are intentional. Several educational symbols use passive electrical pin types. ERC cannot prove circuit behavior or detect every supply-direction error.
- The 340 illustrated manual pages were rendered programmatically. The test checks page counts, nonempty content, text bounds outside the reflowed schematic, the 20 mm line, actual-size outlines and equality of each public PDF and the embedded guide. Sample sheets were inspected visually. Printed accuracy still depends on printer settings.
- The interface supports keyboard movement, part selectors, local progress and an alternate 2D view. Browser checks exercise 360×800, 390×844, 768×1024, 1366×768, 1440×900 and 1920×1080 viewports. These checks do not establish WCAG conformance or a Lighthouse score.

## Reviewed electrical exceptions

| Board | Label | Reason | Physical check |
|---|---|---|---|
| Continuity Practice Board | ISLAND_A | Independent isolated test pad | Check isolation from ISLAND_B |
| Continuity Practice Board | ISLAND_B | Opposite isolated test pad | Check isolation from the connected chain |
| Two-Layer Registration Coupon | ISLAND_A | Independent isolation feature | Check clearance after registration |
| Two-Layer Registration Coupon | ISLAND_B | Second isolation feature | Check separation from ISLAND_A and the stitch path |

## Remaining lab work

Review each exact ordering code, manufacturer pin diagram, lead diameter and courtyard against the stocked package. Generic connectors, passives and sensors have no guaranteed supplier match. Confirm top solder access, unplated connections and physical registration using the actual tool library and local operating procedure. CircuitPro import, material removal, coupon results, physical builds and measurements have no evidence yet. Preserve those statuses until reviewed records exist.

## Design references

- [KiCad 10 PCB Editor and 3D Viewer](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html)
- [KiCad 10 command-line interface](https://docs.kicad.org/10.0/en/cli/cli.html)
- [Texas Instruments NE555 datasheet](https://www.ti.com/lit/ds/symlink/ne555.pdf)
- [LPKF ProtoMat S64](https://www.lpkf.com/en/industries-technologies/research-in-house-pcb-prototyping/products/lpkf-protomat-s64)
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- Device-specific manufacturer references are maintained in curriculum/devices.py and reproduced in the BOM and component guide where a model is identified.
