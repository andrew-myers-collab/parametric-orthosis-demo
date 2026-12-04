// Parametric ankle-foot orthosis (AFO) shell.
// DEMONSTRATION ONLY. Not a medical device. Not for patient use.
// All units are millimeters. Axes for the right side: +X lateral, -X medial,
// +Y toward the toes, +Z up. The left side is a mirror image in X.
// The heel center sits at the origin. The shell is a posterior-leaf style:
// the leg part keeps only the back half above the trimline.
// Language level: OpenSCAD 2021.01. Do not use features of later versions.

/* [Foot] */
foot_length = 240;        // [120:1:320]
forefoot_width = 90;      // [50:1:120]
heel_width = 62;          // [40:1:90]
foot_plate = "full";      // [full, three_quarter]
// Toe wall height at the end of a three_quarter plate. 0 = no wall.
plate_end_wall = 0;       // [0:1:10]

/* [Leg] */
ankle_width = 66;         // [40:1:100]
calf_circumference = 340; // [150:1:450]
shell_height = 320;       // [120:1:450]
ankle_angle = 0;          // [-15:1:15]
side = "right";           // [right, left]

/* [Shell] */
wall_thickness = 3.5;     // [2:0.5:6]
trimline_height = 30;     // [10:1:60]
rim_flare = 4;            // [0:0.5:10]
edge_radius = 5;          // [0:0.5:10]
// Chamfer of the outer rim top edge. 0 = sharp rim.
rim_round = 0;            // [0:0.5:3]

/* [Strap slots] */
strap_slot_count = 2;     // [0:1:4]
strap_slot_width = 30;    // [15:1:50]
// Shift of the slot centers along Y. + is toward the toes. 0 = old position.
strap_slot_offset = 0;    // [-10:1:10]

/* [Ventilation] */
vent_rows = 3;            // [0:1:4]
vent_cols = 2;            // [0:1:4]
vent_diameter = 8;        // [4:1:12]

/* [Hidden] */
$fn = 72;
eps = 0.01;
big = 1000;

assert(side == "right" || side == "left", "side must be right or left");
assert(foot_plate == "full" || foot_plate == "three_quarter",
       "foot_plate must be full or three_quarter");

// Derived values. Keep these in step with derived() in afo.py.
ankle_z = 0.3 * foot_length;
heel_depth = heel_width * 1.1;
ankle_depth = ankle_width * 0.85;
forefoot_depth = forefoot_width * 0.6;
forefoot_y = foot_length - heel_depth / 2 - forefoot_depth / 2;
forefoot_shift = 0.08 * forefoot_width;  // medial shift of the forefoot (-X)
calf_ratio = 0.85;  // calf depth / calf width
// Ramanujan ellipse perimeter, solved for the major axis.
calf_width = calf_circumference /
    (PI / 2 * (3 * (1 + calf_ratio) - sqrt((3 + calf_ratio) * (1 + 3 * calf_ratio))));
calf_depth = calf_width * calf_ratio;
flare_zone = 15;     // rim flare height at the top of the shell
calf_z = shell_height - flare_zone;
lean = tan(ankle_angle);  // +: dorsiflexion, the leg leans toward the toes
plate_end = 0.75 * foot_length - heel_depth / 2;  // three-quarter plate end
slot_gap = 5;        // slot size along Y
slot_y = -11;        // slot center, just behind the anterior cut
slot_z_top = shell_height - 15 - strap_slot_width / 2;
slot_z_bottom = ankle_z + 20 + strap_slot_width / 2;
vent_pitch_x = vent_diameter + 6;
vent_z_lo = ankle_z + 25 + vent_diameter / 2;
vent_z_hi = calf_z - 20 - vent_diameter / 2;

// Y position of the leg axis at height z. The leg pivots at the ankle.
function leg_y(z) = z > ankle_z ? lean * (z - ankle_z) : 0;

// A thin elliptical disk at height z, centered on the leg axis.
module ring(w, d, z) {
    translate([0, leg_y(z), z]) linear_extrude(eps) scale([w / 2, d / 2]) circle(r = 1);
}

// An elliptical prism of height h, from z = 0.
module ellipse_prism(w, d, h) {
    scale([w / 2, d / 2, 1]) cylinder(r = 1, h = h);
}

// Leg body: heel -> ankle -> calf -> flared rim, grown by "off" on each side.
// "ext" extends the body straight up past the rim (for the cavity).
module leg(off, ext) {
    hull() {
        ring(heel_width + 2 * off, heel_depth + 2 * off, 0);
        ring(ankle_width + 2 * off, ankle_depth + 2 * off, ankle_z);
    }
    hull() {
        ring(ankle_width + 2 * off, ankle_depth + 2 * off, ankle_z);
        ring(calf_width + 2 * off, calf_depth + 2 * off, calf_z);
    }
    // Only the outer body gets the rim chamfer: the top disk is rr smaller on each side.
    rr = off > 0 ? rim_round : 0;
    hull() {
        ring(calf_width + 2 * off, calf_depth + 2 * off, calf_z);
        ring(calf_width + 2 * (rim_flare + off), calf_depth + 2 * (rim_flare + off), shell_height - rr);
        ring(calf_width + 2 * (rim_flare + off - rr), calf_depth + 2 * (rim_flare + off - rr), shell_height);
    }
    if (ext > 0)
        hull() {
            ring(calf_width + 2 * (rim_flare + off), calf_depth + 2 * (rim_flare + off), shell_height);
            ring(calf_width + 2 * (rim_flare + off), calf_depth + 2 * (rim_flare + off), shell_height + ext);
        }
}

// Foot outline (heel ellipse hulled to forefoot ellipse), height h.
module foot_outline(off, h) {
    hull() {
        ellipse_prism(heel_width + 2 * off, heel_depth + 2 * off, h);
        translate([-forefoot_shift, forefoot_y, 0])
            ellipse_prism(forefoot_width + 2 * off, forefoot_depth + 2 * off, h);
    }
}

// Everything in front of the heel center (Y > 0).
module front_half() {
    translate([-big / 2, 0, -big / 2]) cube([big, big, big]);
}

// Extrude a 2D shape along X. The 2D x axis becomes Y, the 2D y axis becomes Z.
module yz_extrude() {
    rotate([90, 0, 90]) linear_extrude(height = big, center = true) children();
}

// Anterior cut from the trimline up to the ankle, in the Y-Z plane.
// A circle rounds the inside corner where the foot wall meets the leaf.
module lower_cut_2d() {
    h = ankle_z - trimline_height + eps;
    if (edge_radius > 0) {
        translate([edge_radius, trimline_height]) square([big, h]);
        translate([0, trimline_height + edge_radius]) square([big, h - edge_radius]);
        translate([edge_radius, trimline_height + edge_radius]) circle(r = edge_radius);
    } else {
        translate([0, trimline_height]) square([big, h]);
    }
}

// Anterior cut above the ankle. It follows the leaning leg axis.
module upper_cut() {
    translate([0, 0, ankle_z])
        multmatrix([[1, 0, 0, 0], [0, 1, lean, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
            translate([-big / 2, 0, 0]) cube([big, big, big]);
}

// One strap slot with round ends, in the Y-Z plane.
module slot_2d() {
    hull()
        for (s = [-1, 1])
            translate([0, s * (strap_slot_width - slot_gap) / 2]) circle(d = slot_gap, $fn = 24);
}

module strap_slots() {
    if (strap_slot_count > 0)
        for (i = [0 : strap_slot_count - 1]) {
            z = strap_slot_count == 1
                ? slot_z_top
                : slot_z_top - i * (slot_z_top - slot_z_bottom) / (strap_slot_count - 1);
            translate([0, slot_y + strap_slot_offset + leg_y(z), z]) yz_extrude() slot_2d();
        }
}

// Grid of round holes through the posterior leaf, along Y.
module vents() {
    if (vent_rows > 0 && vent_cols > 0)
        for (i = [0 : vent_rows - 1], j = [0 : vent_cols - 1]) {
            z = vent_rows == 1
                ? (vent_z_lo + vent_z_hi) / 2
                : vent_z_lo + i * (vent_z_hi - vent_z_lo) / (vent_rows - 1);
            x = (j - (vent_cols - 1) / 2) * vent_pitch_x;
            translate([x, 0, z]) rotate([90, 0, 0])
                cylinder(d = vent_diameter, h = big, center = true, $fn = 24);
        }
}

module shell() {
    difference() {
        union() {
            leg(wall_thickness, 0);
            // Sole plate under the full foot.
            translate([0, 0, -wall_thickness]) foot_outline(wall_thickness, wall_thickness);
            // Foot side walls up to the trimline.
            intersection() {
                foot_outline(wall_thickness, trimline_height);
                front_half();
            }
        }
        // Leg cavity, open at the top.
        leg(0, 1);
        // Foot cavity up to the trimline. The anterior cuts open it above.
        intersection() {
            foot_outline(0, trimline_height + eps);
            front_half();
        }
        yz_extrude() lower_cut_2d();
        upper_cut();
        strap_slots();
        vents();
    }
}

// Keep only Y <= plate_end.
module plate_keep() {
    translate([-big / 2, plate_end - big, -big / 2]) cube([big, big, big]);
}

// Toe wall across the plate end: one cube, kept inside the plate outline.
module toe_wall() {
    intersection() {
        translate([-big / 2, plate_end - wall_thickness, 0]) cube([big, wall_thickness, plate_end_wall]);
        foot_outline(wall_thickness, plate_end_wall);
    }
}

module afo() {
    if (foot_plate == "three_quarter")
        union() {
            intersection() {
                shell();
                plate_keep();
            }
            if (plate_end_wall > 0) toe_wall();
        }
    else
        shell();
}

if (side == "left")
    mirror([1, 0, 0]) afo();
else
    afo();
