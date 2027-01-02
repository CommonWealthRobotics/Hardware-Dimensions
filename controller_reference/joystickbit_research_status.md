# ELECFREAKS joystick:bit V2 KIT: CAD reference

**Price follow-up:** the exact without-board kit variant is now verified at $15.90 USD, plus a $16.50 micro:bit V2 board, totaling $32.40. See [controller_price_verified.md](controller_price_verified.md). Geometry research below remains applicable; its earlier unverified-price notes are superseded.

Research date: 2027-01-01. Manufacturer sources below; images visually inspected.

## Identity and layout
- Requested listing: https://shop.elecfreaks.com/collections/all/products/elecfreaks-micro-bit-joystick-bit-v2-kit
- Manufacturer identifies board as EF08231. Its documentation distinguishes bare white PCB “Joystick bit V2” from blue/red grip-equipped “Joystick bit V2 Plus”; the documentation links the requested KIT listing. Model the grip-equipped kit, not only the bare PCB.
- Exactly ONE joystick, on the left: lime-green square base with round white thumb cap. Four right-side black buttons form a diamond: D top, C left, F right, E bottom. Two diagonal twin-button packages sit beneath the right grip plate. Do not add a second stick.
- Left grip is cyan/blue, right grip red. Rounded outside edges sweep downward into two long lobes; central lower edge has a deep open concavity. These are thin plate-style handles, NOT thick sculpted console-controller grips.
- Manufacturer exploded assembly shows four separate grip plates: front and back on each side, secured by four bolts/nuts through PCB. Front left plate has rounded-square joystick opening; front right plate has four separate button openings. Rear left has small slots visible in exploded illustration.
- micro:bit installs centrally above the long black bottom-edge socket, gold contacts downward into socket, LED matrix and A/B buttons facing the operator. Its PCB is parallel to controller PCB, NOT perpendicular like an upright display. Installed micro:bit substantially covers central white PCB electronics.
- Bare PCB also shows vibration motor and buzzer to left of center and small slide switch along top edge toward right of center.
- Manufacturer explicitly specifies TWO AAA batteries. No rear photograph establishing exact holder shape, placement, orientation, or depth was located; these details remain unconfirmed. Do not label guessed rear dimensions as measured.

## Published dimensions (millimetres)
| Measurement | Value | Evidence |
| --- | --- | --- |
| Grip-equipped KIT overall front outline width | 138.1 | joystick_v2_04.png |
| Grip-equipped KIT overall front outline height | 71.5 | joystick_v2_04.png |
| Bare PCB overall width | 109.61 | joystick_v2_15.png |
| Bare PCB overall height | 49.56 | joystick_v2_15.png |
| Bare PCB mounting hole diameter | 3.2 | joystick_v2_15.png; illustrated at upper-left hole |
| Grip upper screw center horizontal spacing | 62.4 | joystick_v2_04.png |
| Grip lower screw center horizontal spacing | 66.6 | joystick_v2_04.png |
| Upper screw center vertical offset from top outline | 4.67 | joystick_v2_04.png |

The 6.46 annotation in joystick_v2_04.png is near the lower-left screw and local lower edge; its reference is less clear, so do not apply it as a hole diameter or overall-depth measurement. Published images give no thickness dimension. Units are interpreted as mm from physical scale and manufacturer dimensioning convention; the drawings do not print an explicit units legend.

## Optional visual modeling estimates, NOT published measurements
Coordinates use front-view origin at upper-left of the 138.1 x 71.5 mm grip outline, X right, Y down. Estimated from drawing joystick_v2_04.png (roughly 3.60 px/mm); typical uncertainty 1–2 mm. Use front photo for shape validation.
- Stick center approximately (30, 24) mm; white cap about 12 mm diameter; green square base approximately 18 mm wide.
- Button centers: D approximately (110, 17), C (103, 24), F (117, 24), E (110, 31) mm. Black button caps approximately 7 mm across, rounded square rotated roughly 45 degrees.
- Lower screw row approximately Y=43 mm; upper row Y=4.67 mm (published offset). Upper screws about X=38.7 and101.1 mm; lower screws about X=36.3 and102.9 mm. Horizontal pair spacings are published but individual X coordinates are estimates.
- Socket body approximately X=41..97 mm, Y=35..45 mm. The central cutout starts near Y=48 mm, while handles continue to Y=71.5 mm.
- PCB thickness, plate thickness, spacer gaps, battery holder geometry and total Z envelope have NOT been established. A CAD rendering may approximate these but must disclose it; do not treat standard 1.6 mm PCB thickness as source-confirmed.

## Price and included micro:bit
No current explicit USD price was retrievable. Manufacturer product page and public product .js endpoint return HTTP429/403. Retail alternatives also returned HTTP403/429. No price should be inferred from memory, from a different SKU, or from a different currency.
Exact standalone KIT contents (especially whether micro:bit is included) could not be confirmed from listing. The manufacturer football-kit lesson lists micro:bit as “Prepare Yourself”; that is a different bundled product and is not conclusive for this listing. Photos show installed micro:bit for orientation only.

## Sources and local files
Primary manufacturer documentation:
https://github.com/elecfreaks/learn-en/blob/master/microbitExtensionModule/joystick_bit_v2.md
Raw documentation saved as joystick_bit_v2.md:
https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/joystick_bit_v2.md

New manufacturer documentation mirror:
https://github.com/elecfreaks/learn.elecfreaks.com/blob/main/i18n/en/docusaurus-plugin-content-docs/current/microbit/octopus-series/expansion-board/joystick-bit-v2.md
Assembly lesson:
https://github.com/elecfreaks/learn.elecfreaks.com/blob/main/i18n/en/docusaurus-plugin-content-docs/current/microbit/microbit-smart-car/cutebot-fun-football-game-kit/cases-libraries/introduction-to-joystickbit-v2.md

Images (all files stored alongside this report):
- `joystick_v2_01.png` — KIT front photo with micro:bit installed
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_01.png
- `joystick_v2_02.png` — bare PCB front photo
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_02.png
- `joystick_v2_03.png` — KIT front photo without micro:bit
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_03.png
- `joystick_v2_04.png` — KIT dimensioned front drawing
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_04.png
- `joystick_v2_15.png` — bare PCB dimensioned front drawing
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_15.png
- `joystick_v2_01.jpg` — bare board held in hands with micro:bit installed
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_01.jpg
- `joystick_v2_05.png` — joystick detail
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_05.png
- `joystick_v2_08.png` — four button detail
  https://raw.githubusercontent.com/elecfreaks/learn-en/master/microbitExtensionModule/images/joystick_v2_08.png
- `joystick_install_handle.png` — manufacturer exploded assembly; four thin handle plates, PCB, bolts/nuts
  https://wiki-media-ef.oss-cn-hongkong.aliyuncs.com/docs/microbit/interesting-case/cutebot-fun-football-game-kit/cases-libraries/images/install-handle-01.png

Access limitations: vendor public JSON https://shop.elecfreaks.com/products/elecfreaks-micro-bit-joystick-bit-v2-kit.js returned HTTP429. wiki.elecfreaks.com had local certificate issuer verification failure; verification was not disabled. docs.elecfreaks.com did not resolve. No access restrictions bypassed. GitHub raw manufacturer references and documented image CDN fetched successfully.
