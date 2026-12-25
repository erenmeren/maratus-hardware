"""Mechanical constants shared by tools/pcb.py and tools/enclosure.py. All values in mm.

The PCB sits entirely behind the panel with its parts facing the display, the display is the lid of a one-piece
body, and a cover lens lies over it (the lens body, tools/enclosure.py).
PCB frame: origin at the board's top-left corner seen from the device FRONT (= KiCad top view, the part side),
x to the right, y down. Panel data: Startek KD040WXFID017, no touch (docs/reference/KD040WXFID017.pdf p.6).
"""
PANEL_W, PANEL_H, PANEL_T = 77.00, 80.00, 2.30   # LCM outline and thickness (p.6)
PANEL_AA = (2.57, 2.70, 71.86, 70.18)            # lit area in the front view: left, top, width, height; 7.12 below it
TAIL_LEN = 48.10                                 # tail folded once round the panel's bottom edge: its end this far
                                                 # above that edge (p.6 folded view, +/-0.5); 51.05 unfolded
LCD_TAIL_FRONT_X, LCD_TAIL_W = 33.56, 10.5       # left edge of the tail in the front view, tail width: 0.31 mm beside
                                                 # the panel's centre line (p.6 rear view, and the front view's lines
                                                 # in KD040WXFID017_spec_v1.2.pdf); J2 stands on the tail's line
                                                 # (design-spec section 8)
# Where the tail leaves the panel (p.6; measured on the drawing where it gives no figure, +/-0.5 mm): a neck from 24.8
# to 53.0 mm from the panel's left edge in the front view and, beside it, the backlight's own lead, 59.1 to 61.3 mm,
# soldered under tape onto the tail's wide part. Folded, both turn round the panel's bottom edge, at most 1.00 mm beyond
# it (folded view), and the wide part, 53.06 mm wide and 15.03 mm long, lies flat on the panel's back from that edge
# up to 16.1 mm; the tail goes on from there 10.50 mm wide. FPC 0.13 mm thick, its end 0.30 mm with the stiffener.
TAIL_NECK, TAIL_BL_LEAD, TAIL_BEND = (24.8, 53.0), (59.1, 61.3), 1.00
TAIL_WIDE = (38.8, 53.06, 16.1)                  # centre from the panel's left edge, width, length on the panel's back
TAIL_JOINT = (57.3, 63.5, 5.0, 11.0)             # the lead's joint under tape: x from the left edge, y above the bottom edge
FPC_T, FPC_END_T = 0.13, 0.30

PCB_W, PCB_H, PCB_T = 74.0, 73.2, 1.2            # straight edges, no tabs (owner, 2026-12-23)
PCB_R, PCB_R_BOTTOM = 2.0, 5.0                   # outline corner radius: top, bottom (the body's round corners are close there)
PANEL_X0 = (PCB_W - PANEL_W) / 2                 # panel left edge in the PCB frame (-1.5)
PANEL_Y0 = -11.363                               # panel top edge. Its lit area lies at 1.07 / -8.663 (71.86 x 70.18).
                                                 # The strip above the PCB is for the antenna
PANEL_Y1 = PANEL_Y0 + PANEL_H                    # panel bottom edge (68.64)

LCD_TAIL_X = PANEL_X0 + LCD_TAIL_FRONT_X + LCD_TAIL_W / 2    # tail centre in the PCB frame: 37.31
# The tail is too long for one fold: folded once, its end would lie at y 20.54, under the P4. It folds a second time,
# back towards the board, and enters J2 from the north (J2's opening faces north, at FFC_MOUTH_Y). Its 5.0 mm
# stiffener goes about 2.5 mm into J2 and stands 2.5 mm out of it, flat, about 0.5 mm over the board: no part
# under it. The second fold lies near TAIL_FOLD_Y; 5 mm of the tail go into that fold and the slope down to J2.
# Startek can make the tail shorter for production (one fold, J2 turned round).
FFC_MOUTH_Y = 47.0
TAIL_FOLD_Y = (FFC_MOUTH_Y + 2.5 + PANEL_Y1 - TAIL_LEN + 5.0) / 2     # 37.5

# M2 screws, 2.2 mm (design-spec sections 7 and 9), mirrored about the board's middle (owner, 2026-12-23): H1 and H2
# below the user key's flange, H3 and H4 in the bottom corners. Four and no more (owner, 2026-12-23): how far a
# push on the rear socket bends the board between them is in tools/board_bend.py.
HOLES = [(3.5, 10.5), (70.5, 10.5), (3.5, 68.5), (70.5, 68.5)]
HOLE_D = 2.2

# Positions the enclosure needs (PCB frame). Kept in step with FIXED in tools/pcb.py.
USB_X = PCB_W / 2                                # USB-C receptacle centre on the bottom edge: in the middle
                                                 # (owner, 2026-12-13: bottom option A)
USB_MOUTH = 73.99                                # its mouth stands 0.6 mm behind the body's outer face (owner, 2026-12-24): a
                                                 # soft plug closes it level with the face when the Core lives on a Dock. A
                                                 # cable's overmould stops on the face, 1.85 mm from the mouth at most
                                                 # (GCT_USB4105_drawing.pdf p.1), so every plug still goes fully in
USB_SEAT = (11.4, 5.4)                           # the plug's shallow oval seat in the outer face, as deep as the mouth lies
REAR_PADS = (37.0, 61.5)                         # the rear socket P1 on the BACK of the board, rows horizontal, above the
                                                 # USB-C receptacle, whose data pair passes between its middle columns
# P1 (owner, 2026-12-24: a pin socket a developer can use, closed by a plug): Kinghelm KH-2.54FH-2X12P-H5.0, 2 x 12 at
# 2.54 mm (docs/reference/kinghelm_kh-2.54fh-2x12p-h5.0.pdf). Its face lies PLUG_SKIN behind the rear face: the plug's
# skin fills that and is level with the rear.
SOCKET_PITCH = 2.54
TARGETS = [(REAR_PADS[0] + (i - 5.5) * SOCKET_PITCH, REAR_PADS[1] + dy) for dy in (-SOCKET_PITCH / 2, SOCKET_PITCH / 2)
           for i in range(12)]                   # its contacts
SOCKET = (30.98, 5.0, 5.0)                       # +/-0.3, +/-0.15, +/-0.15
SOCKET_TAIL = (0.6, 3.0)                         # through the board, soldered on the part side
SOCKET_PLAY = (0.36, 0.30)                       # the opening in the floor round the socket: left and right, top and bottom
SOCKET_LEAD = 1.0                                # it widens towards the top of the device by this at the floor's inside: the
                                                 # board is tilted in, USB-C mouth first (tools/check_insertion.py)
PLUG_SKIN = 0.6
REAR_PADS_SIZE = (11 * SOCKET_PITCH + 1.6, SOCKET_PITCH + 1.6)   # its copper on the board: 1.6 mm pads
# The user key: C&K KMR231G LFS on the board's back under a round key flush with the rear face, at the top right seen
# from the back (owner, 2026-12-12), as far from the side as from the top of the outline (owner, 2026-12-13) and far
# enough in for the switch to stand on the board inside its straight top edge (owner, 2026-12-23).
KEY_CORNER = 18.0                                # from the side and from the top of the body's outline, seen from the back
USER_KEY = (-6.293 + KEY_CORNER, -15.977 + KEY_CORNER)   # (11.707, 2.023); the outline's OX0, OY0 of tools/enclosure.py
KEY_D, KEY_HOLE, KEY_RECESS = 11.0, 11.4, 0.10   # key, its hole through the floor, face behind the rear face
KEY_FLANGE = (13.4, 0.6)                         # behind the floor: diameter, thickness
SWITCH_H, SWITCH_H_MAX = 1.9, 2.1                # ck_kmr2.pdf p.1 (height code 2: 1.9 mm), p.2: 1.9 +/-0.2 (plunger top)
KEY_SEAT = 0.2                                   # the flange's seat, sunk into the floor's inside face
KEY_SET = (1.75, 1.80, 1.85, 1.90, 1.95, 2.00, 2.05)   # trial keys (owner, 2026-12-13: "no play, no sound when it is
                                                 # shaken, solid"): key-NNN's nub ends where the plunger of a switch
                                                 # NNN/100 mm high is, so it rests on it with no play and presses a
                                                 # taller one by the difference. The first one down the list that does
                                                 # not rattle presses its switch 0 to 0.05 mm (travel 0.25 +/-0.1).
KEY_DISH = (10.0, 0.6)                           # finger dish in the key's face (owner, 2026-12-13: "like a finger seat"):
                                                 # spherical, 10.0 mm across at the face, 0.6 mm deep at the centre;
                                                 # sphere radius 21.1 mm, about a keycap's dish. Rim stays flush.
# Bottom wall (owner, 2026-12-13: bottom option A): the USB-C opening in the middle and a row of six round holes either
# side of it, mirrored, 22 mm from its centre, at its height. The speaker lies behind the left row; the right row lets
# air through.
SOUND_ROWS = (USB_X - 22.0, USB_X + 22.0)        # row centres
SOUND_HOLES = (6, 1.2, 1.55)                     # holes per row, diameter, pitch
# The speaker (owner, 2026-12-23: speech and melodies instead of the buzzer, soldered like it): FUET FS-1340 on the part side
# (fuet_fs-1340.pdf p.6), sound opening to the front. The air behind it goes through four slots in the board into a closed
# chamber on the floor. Foam on its front rim and beside it leads the sound to the holes: without it the air inside the
# body takes up most of it.
SPEAKER = (14.6, 64.7)                           # its middle; solder side of its contacts towards the top
SPEAKER_SIZE = (13.0, 13.0, 4.0)                 # +/-0.2 each
FOAM = 1.5                                       # width of the soft foam strips
CHAMBER = ((0.2, 30.0), (6.9, 30.0), (6.9, 57.6), (21.0, 57.6), (21.0, 73.2), (0.2, 73.2))   # outside of its wall
CHAMBER_WALL, CHAMBER_GAP = 1.0, 0.3             # the wall ends this far under the board: 0.5 mm foam, closed cells
ANTENNA = (47.0, -4.9, 42.0, 7.0)                # centre x, centre y, length, width of the flex antenna on the floor
                                                 # (its lower edge 1.4 mm above the board; its end 8.8 mm from the
                                                 # key's face, which may be aluminium, 7.6 mm from its flange)
# The lock point: a brass insert with an M4 thread, melted into the body from the rear with a soldering iron, level with the
# rear face (owner, 2026-12-24), on the centre line, 11 mm above the socket's middle. ruthex RX-M4Sx4.0, the maker's size table:
# 6.3 mm outside, 4.0 mm long, hole 5.6 mm and at least 1 mm deeper than the insert, at least 2.1 mm of plastic round it.
DOCK_LOCK = [(REAR_PADS[0], REAR_PADS[1] - 11.0)]
LOCK_INSERT = (6.3, 4.0)                         # outside diameter, length
LOCK_HOLE = (5.6, 5.0)                           # diameter, depth. A screw may reach 5 mm into the Core and no further
LOCK_BOSS, LOCK_ROOF = 10.0, 0.4                 # boss round it; plastic left between the hole's end and the board
# Magnets that hold the Core on a Dock: four discs (owner, 2026-12-24), each under a thin skin of the floor: a pair either side
# above the socket and a pair 33 mm higher, clear of the user key and 13 mm from the antenna. The lower pair with the north
# pole outwards, the upper with the south pole: a Core turned by half a turn is pushed away. The speaker has a magnet of its
# own near the lower left one: test its sound with the magnets fitted.
MAGNET_D, MAGNET_T = 10.0, 2.0                   # N42 disc, magnetised through its thickness
DOCK_MAGNETS = [(REAR_PADS[0] + dx, y) for y in (51.0, 18.0) for dx in (-23.5, 23.5)]

# Stack. Z = 0 on the PCB's part side, +Z towards the display.
FLOOR_T = 1.6
STANDOFF = SOCKET[2] + PLUG_SKIN - FLOOR_T       # PCB back to the floor: 4.0
PART_H = 4.0                                     # tallest part (speaker, fuet_fs-1340.pdf p.6)
GAP_PARTS_PANEL = 0.5
