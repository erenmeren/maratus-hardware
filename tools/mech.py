"""Mechanical constants shared by tools/pcb.py and tools/enclosure.py. All values in mm.

Slim layout (2026-11-10): the touch glass reaches the edge of the housing on all four sides, the PCB sits
entirely behind the panel with its parts facing the display, the display is the lid of a one-piece body.
PCB frame: origin at the board's top-left corner seen from the device FRONT (= KiCad top view, the part side),
x to the right, y down. Panel data since 2026-12-12: Startek KD040WXFID017, no touch (docs/reference/KD040WXFID017.pdf
p.6); until then the Newhaven NHD-4.0-480480AF-MSXP-CTP (77.86 x 81.84 x 4.15 with its touch glass, two tails).
tools/enclosure.py is drawn for the Newhaven panel and stops with a message until it is drawn again.
"""
PANEL_W, PANEL_H, PANEL_T = 77.00, 80.00, 2.30   # LCM outline and thickness (p.6)
PANEL_GLASS_T = 0.0                              # no touch glass in front of the TFT glass the tail leaves from
PANEL_AA = (2.57, 2.70, 71.86, 70.18)            # lit area in the front view: left, top, width, height; 7.12 below it
TAIL_LEN = 48.10                                 # tail folded once round the panel's bottom edge: its end this far
                                                 # above that edge (p.6 folded view, +/-0.5); 51.05 unfolded
LCD_TAIL_FRONT_X, LCD_TAIL_W = 33.25, 10.5       # left edge of the tail in the front view (centred as p.6's front view
                                                 # draws it; its rear view dimensions 33.56 to the far edge, 0.31 mm
                                                 # to the right: the tail twists that much over 48 mm), tail width

PCB_W, PCB_H, PCB_T = 74.0, 72.0, 1.2
PCB_R = 2.0                                      # outline corner radius
PANEL_X0 = (PCB_W - PANEL_W) / 2                 # panel left edge in the PCB frame (-1.93)
PANEL_Y0 = -9.25                                 # panel top edge: the strip above the PCB is for the antenna. The lit
                                                 # area stays where the Newhaven panel had it (top at -6.55)
PANEL_Y1 = PANEL_Y0 + PANEL_H                    # panel bottom edge (70.75)

LCD_TAIL_X = PANEL_X0 + LCD_TAIL_FRONT_X + LCD_TAIL_W / 2    # tail centre in the PCB frame: 37.0
# The tail is too long for one fold: folded once, its end would lie at y 22.65, under the P4. It folds a second time,
# back towards the board, and enters J2 from the north (J2's opening faces north, at FFC_MOUTH_Y). Its 5.0 mm
# stiffener goes about 2.5 mm into J2 and stands 2.5 mm out of it, flat, about 0.5 mm over the board: no part
# under it. The second fold lies near TAIL_FOLD_Y; 5 mm of the tail go into that fold and the slope down to J2.
# Startek can make the tail shorter for production (one fold, J2 turned round).
FFC_MOUTH_Y = 47.0
TAIL_FOLD_Y = (FFC_MOUTH_Y + 2.5 + PANEL_Y1 - TAIL_LEN + 5.0) / 2     # 38.6

HOLES = [(3.5, 3.5), (PCB_W - 3.5, 3.5), (3.5, PCB_H - 3.5), (PCB_W - 3.5, PCB_H - 3.5)]   # M2 screws, 2.2 mm
HOLE_D = 2.2

# Positions the enclosure needs (PCB frame). Kept in step with FIXED in tools/pcb.py.
USB_X = 57.0                                     # USB-C receptacle centre on the bottom edge
USB_TAB = (12.0, 1.2)                            # the board's tab under the receptacle: width, length beyond the bottom
                                                 # edge. It brings the receptacle's mouth to 1.39 mm behind the body's
                                                 # outer face (GCT_USB4105_drawing.pdf p.1: a plug mates up to 1.85 mm)
REAR_PADS = (37.0, 66.0)                         # contact part P1 on the BACK of the board, long axis horizontal
# P1 since 2026-11-19 (owner): Promax NF9642-20PA, docs/reference/promax_NF9642-20PA.pdf p.1 and Promax's STEP of
# 2026-11-23. Its housing stands 4.50 mm on the board's back (owner, 2026-11-23: the standard 4.50 mm housing, not a
# 3.50 mm one for USD 2000 of tooling) and goes through the floor: contact faces 0.10 mm behind the rear face (3.0 + 1.6).
REAR_PADS_SIZE = (29.1, 4.5)                     # its pins' copper on the board: 2 x 10 at 3.00 mm, rows 2.40 mm, 2.1 mm pads
CONTACT_BASE = (50.4, 7.4, 2.5)                  # housing on the board: length, width (round ends), height
CONTACT_BOSS = (38.0, 5.5, 2.0)                  # its raised part with the contacts, through the floor
BUZZER_X = 23.5                                  # centre of the row of three sound slots in the bottom wall
SERVICE_SW = (BUZZER_X - 4.8, 69.5)              # part side, side-actuated, plunger 0.5 mm inside the bottom edge:
                                                 # its slot is the fourth in the row of the buzzer's three (2.4 mm pitch)
BUZZER = (BUZZER_X + 2.3, 58.5)                  # part side. Until 2026-11-19 at (23.5, 62): P1's left pins come
                                                 # through the board there; 2.3 mm right of the slots to clear the
                                                 # touch connector J4 (gone since 2026-12-12)
ANTENNA = (PCB_W / 2, PANEL_Y0 + 4.6, 42.0, 7.0)  # centre x, centre y, length, width of the flex antenna on the floor
# The lock point: one M4 thin nut in the floor, on the centre line above the pad window (owner, 2026-11-14: one
# metal point, not screw holes; the Dock hides what goes into it, and other makers' stands can use the same
# thread). Nothing is on the back of the board there. Before: four, then two bosses for M2 screws.
DOCK_LOCK = [(REAR_PADS[0], 55.0)]
LOCK_NUT = (7.0, 2.2)                            # M4 thin nut, ISO 4035: across flats, height
# Magnets that hold the Core on a Dock (2026-11-12): one disc under a thin skin of the floor at each place, a stack
# of two in the Dock's front opposite it. Owner, 2026-11-15: one pair, level with the contact field and the same
# distance either side of it, as near to it as it goes. The left one cannot go nearer: the buzzer is a magnetic one
# and stands above the board there (the magnet's edge is 0.75 mm outside the buzzer's outline, its centre 10.8 mm
# from the buzzer's): test the buzzer with the magnets fitted. The right one lies under the USB-C receptacle.
# Before: four, an outer pair for BAR and an inner pair for FLOAT, 9.5 and 18.6 mm above the field.
# Since 2026-11-19 (owner: the magnets may move) 10.5 mm higher: P1's housing, 50.4 mm long, reaches under both old
# places, and beside it the screw bosses are in the way. The left one is again 0.75 mm outside the buzzer's outline.
MAGNET_D, MAGNET_T = 10.0, 2.0                   # N42 disc, magnetised through its thickness
DOCK_MAGNETS = [(REAR_PADS[0] - 23.5, REAR_PADS[1] - 10.5), (REAR_PADS[0] + 23.5, REAR_PADS[1] - 10.5)]  # (13.5, 55.5), (60.5, 55.5)

# Stack. Z = 0 on the PCB's part side, +Z towards the display.
STANDOFF = 3.0                                   # PCB back to the floor: screw bosses. 3.0 since 2026-11-23 for P1's 4.50 mm housing (was 2.0;
                                                 # until 2026-11-14 also the B3U-1000P, 1.6 mm)
PART_H = 4.0                                     # tallest part (buzzer, cmt-8504-100-smt.pdf p.1)
GAP_PARTS_PANEL = 0.5
