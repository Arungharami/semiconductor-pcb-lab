# Board review ledger

FAU Semiconductor Virtual PCB Laboratory  
Professor María Mercedes Larrondo-Petrie, Ph.D. · Faculty Advisor and Project Lead  
Arun Kumar Gharami · Ph.D. Researcher and Platform Developer  
Florida Atlantic University · College of Engineering and Computer Science · Department of Electrical Engineering and Computer Science

Distances and lengths are in millimeters. Ring is the minimum nominal radial margin from pad width and hole size. Verify the actual part and tool tolerances before use. Supply spacing is pad center distance to the closest capacitor on the positive rail. Check the routed return separately.

| Design | Sides | Parts | Holes | Ring | Trace sum | Supply spacing | Inspect before build |
|---|---:|---:|---:|---:|---:|---:|---|
| 2N3904 Transistor Switch | 1 | 7 | 15 | 0.35 | 93.68 | — | Follow the included 40 x 32 mm KiCad layout. Match the exact transistor pinout and LED cathode before assembly. |
| Power Indicator | 1 | 3 | 6 | 0.35 | 81.28 | — | Place parts clockwise around the outline with the LED visible at the edge. |
| Button Pull-up | 1 | 4 | 10 | 0.35 | 200.39 | — | Place the button near an edge. Use opposite electrical contacts on a four-leg tactile switch. |
| Button Pull-down | 1 | 4 | 10 | 0.35 | 241.66 | — | Place the pull-down alongside the output header. Keep the press area clear. |
| Divider Reference | 1 | 4 | 8 | 0.35 | 144.78 | — | Put the resistors in a line and place the output at their midpoint. |
| Potentiometer Reference | 1 | 3 | 7 | 0.32 | 109.86 | — | Keep the adjustment shaft accessible. Confirm the wiper pin against the actual part. |
| Light Sensor Divider | 1 | 4 | 8 | 0.35 | 121.92 | — | Put the photoresistor at an edge, clear of tall parts and shadows. |
| Thermistor Divider | 1 | 4 | 8 | 0.35 | 119.38 | — | Place TH1 at the edge away from heat-producing parts. |
| RC Low-pass | 1 | 4 | 8 | 0.35 | 119.38 | — | Place the capacitor next to the output and keep the ground return short. |
| RC High-pass | 1 | 4 | 8 | 0.35 | 144.78 | — | Locate input and output at opposite ends, with the capacitor inline. |
| Diode Polarity Protection | 1 | 4 | 8 | 0.35 | 129.54 | — | Place D1 directly after J1. Mark its band and both connector polarities. |
| Dual-Color Indicator | 1 | 6 | 13 | 0.35 | 320.04 | — | Route the two branches like a fork. Give each LED its own resistor. |
| Continuity Practice Board | 1 | 7 | 8 | 0.40 | 133.35 | — | Group pads in three separated pairs. Deliberately connect only the copper pair directly. |
| Reed Switch Indicator | 1 | 4 | 8 | 0.35 | 127.00 | — | Keep the reed at a clear edge. Follow the supplier's lead-forming guidance for the glass package. |
| Open-drain Pull-up Adapter | 1 | 4 | 8 | 0.35 | 133.35 | — | Keep signal and ground beside one another at both headers. |
| LED Current Comparison | 1 | 5 | 10 | 0.35 | 153.03 | — | Build two parallel branches and leave probe access on both resistors. |
| Push-button MOSFET Switch | 1 | 6 | 10 | 0.35 | 276.13 | — | Place the bottom-mounted FET on B.Cu and confirm the footprint orientation from the copper side. Use an approved SMD coupon before routing the fine pads. |
| RC Reservoir Demonstrator | 1 | 6 | 12 | 0.35 | 235.05 | — | Put the polarized capacitor next to the test header and label its positive pad. |
| Audio Attenuator | 1 | 4 | 8 | 0.35 | 144.78 | — | Keep signal and return together near both connectors. Use a high-impedance output instrument. |
| TRS Breakout | 1 | 2 | 6 | 0.35 | 59.06 | — | Place the jack on the enclosure edge. Choose the header pin order after confirming the jack footprint. |
| Two-Layer Registration Coupon | 2 | 6 | 6 | 0.50 | 98.42 | — | Route TP1 to V1 on F.Cu, V1 to V2 on B.Cu, and V2 to TP2 on F.Cu. Put alignment targets in the approved coupon area. Verify top access on TP1.1, TP2.1, V1.1, V2.1. |
| Power Distribution Breakout | 2 | 6 | 12 | 0.35 | 210.28 | — | Use F.Cu for the supply trunk and B.Cu for return. Keep transition pads exposed and use individual return branches. Verify top access on C1.1, C2.1, J1.1, J2.1, J3.1, J4.1. |
| Dual Divider Reference | 2 | 6 | 13 | 0.35 | 283.21 | — | Use F.Cu for the midpoint signals and B.Cu for ground returns to the input. Expose ground stitches. Verify top access on J1.2, J2.1, J2.3, R1.2, R2.1, R2.2, R4.2. |
| Inverting Logic Probe | 2 | 6 | 24 | 0.35 | 255.27 | C1 to U1.14 · 5.715 | Place bypass beside supply connections. Leave unused outputs 4, 6, 8, 10 and 12 open. Route output on top and return on bottom. Verify top access on C1.2, J1.2, J2.1, J2.2, J3.2, R1.1, R1.2, U1.1, U1.11, U1.13, U1.3, U1.5, U1.7, U1.9. |
| Schmitt RC Button | 2 | 8 | 28 | 0.35 | 336.27 | C1 to U1.14 · 5.715 | Keep RC next to U1.1 and the switched trace away from output. Unused outputs stay open. Verify top access on C1.2, C2.1, C2.2, J1.2, J2.2, R1.1, R1.2, R2.2, U1.11, U1.13, U1.3, U1.5, U1.7, U1.9. |
| 555 Pulse Generator | 2 | 8 | 22 | 0.35 | 404.59 | C3 to U1.8 · 5.715 | Place the timing network against pins 2, 6 and 7, separated from the output. Keep the bypass close. Verify top access on C1.1, C1.2, C2.1, C2.2, C3.2, J1.2, J2.2, R2.2, U1.1, U1.2, U1.5, U1.6. |
| Buffer for Analog Sensors | 2 | 5 | 17 | 0.32 | 252.73 | C1 to U1.8 · 5.715 | Place the feedback loop right beside each amplifier. Route the output and wiper apart with a short ground return. Verify top access on C1.2, J1.2, J2.1, J2.2, RV1.1, U1.1, U1.2, U1.4, U1.6, U1.7. |
| Non-inverting Amplifier | 2 | 8 | 22 | 0.35 | 323.89 | C1 to U1.8 · 5.715 | Keep FB compact and away from connectors. Route it on the component-side copper without a layer transition. Verify top access on C1.1, C1.2, J1.1, J1.2, J2.2, J3.1, J3.2, R1.2, R3.2, U1.1, U1.4, U1.8. |
| Potentiometer Threshold Comparator | 2 | 8 | 23 | 0.32 | 324.49 | C1 to U1.8 · 5.715 | Keep input wiring away from the switching output. Leave the unused comparator output U1.7 open. Verify top access on C1.2, J1.2, J2.2, J3.1, J3.2, R1.2, R2.2, RV1.1, RV1.3, U1.1, U1.4, U1.6. |
| I2C Pull-up Breakout | 2 | 5 | 14 | 0.35 | 240.07 | — | Keep SDA and SCL short on top with an adjacent bottom return. Check combined pull-ups on attached modules. Verify top access on C1.1, J1.1, J1.3, J2.1, J2.3, R1.1, R2.1, R2.2. |
| SPI Header Adapter | 2 | 6 | 20 | 0.35 | 398.78 | — | Put series resistors toward the controller. Route a short bottom return under the top signal group. Verify top access on C1.1, J1.1, J1.2, J1.5, J2.2, J2.3, J2.4, J2.5, R1.2, R2.2, R3.1. |
| UART Crossover Adapter | 2 | 4 | 8 | 0.35 | 126.36 | — | Send one signal down a bottom-layer detour and use accessible stitches. Keep connector orientations clear. Verify top access on J1.2, J1.3, J2.1, J2.3, TP1.1. |
| PWM LED Input | 2 | 7 | 12 | 0.35 | 326.30 | — | Keep switching loop compact on top. Return load and signal currents to the supply entry through deliberate paths. Verify top access on D1.1, J1.1, J1.2, J2.2, R1.2, R2.2, R3.1. |
| Two-Channel MOSFET LEDs | 2 | 10 | 17 | 0.35 | 686.53 | — | Mirror the two branches physically. Route each gate separately from the drain traces and share a bottom return. Verify top access on D1.1, D1.2, D2.1, D2.2, J1.2, J2.2, J2.3, R1.1, R1.2, R2.1, R2.2, R3.2, R4.2. |
| Selectable RC Filter | 2 | 7 | 15 | 0.35 | 360.08 | — | Use symmetric top branches and a common bottom return. Keep output clear of the input. Verify top access on C1.2, C2.2, J1.1, J1.2, J2.1, J2.2, R1.1, R2.1, SW1.2. |
| Dual Rail Decoupling Coupon | 2 | 8 | 14 | 0.35 | 290.33 | — | Use a top power path and bottom return. Put the bypass parts right by the test load with nearby ground probe pads. Verify top access on C1.1, J1.1, J2.1, R1.1, R1.2, SW1.1, TP1.1, TP2.1. |
| Voltage and Current Test Fixture | 2 | 5 | 8 | 0.35 | 125.73 | — | Bring both sense branches directly from the resistor pads, away from current traces. Route the load return on bottom. Verify top access on J1.1, J1.2, J2.2, R1.1, TP1.1. |
| Passive Stereo Summing Board | 2 | 6 | 12 | 0.35 | 226.06 | — | Space left and right inputs apart. Route a continuous bottom return under their signal paths. Verify top access on J1.1, J1.2, J2.2, J3.2, R1.1, R3.2. |
| LED Logic AND Indicator | 2 | 8 | 29 | 0.35 | 287.65 | C1 to U1.14 · 5.715 | Keep each logic input short. Place the bypass near U1 and leave unused outputs 6, 8 and 11 open. Verify top access on C1.2, D1.1, D1.2, J1.2, J2.3, R1.2, R2.2, R3.2, U1.10, U1.12, U1.13, U1.4, U1.5, U1.7, U1.9. |
| Sensor Input Protection Fixture | 2 | 8 | 16 | 0.35 | 462.28 | — | Keep the loop from the clamp to rail and ground short. Put the output test point between R1 and the diodes. Verify top access on C1.2, D1.1, D2.2, J1.2, J2.2, J3.1, J3.2, R2.1, R2.2. |
