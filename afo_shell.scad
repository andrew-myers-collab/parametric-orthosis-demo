// Parametric ankle-foot orthosis (AFO) shell.
// DEMONSTRATION ONLY. Not a medical device. Not for patient use.
// All units are millimeters. Axes: +X lateral/medial, +Y toward the toes, +Z up.
// The heel center sits at the origin. The shell is a posterior-leaf style:
// the leg part keeps only the back half above the trimline.

/* [Foot] */
foot_length = 240;        // [120:1:320]
forefoot_width = 90;      // [50:1:120]
heel_width = 62;          // [40:1:90]

/* [Leg] */
ankle_width = 66;         // [40:1:100]
calf_circumference = 340; // [150:1:450]
shell_height = 320;       // [120:1:450]

/* [Shell] */
wall_thickness = 3.5;     // [2:0.5:6]
trimline_height = 30;     // [10:1:60]

/* [Strap slots] */
strap_slot_count = 2;     // [0:1:4]
strap_slot_width = 30;    // [15:1:50]

/* [Hidden] */
$fn = 72;
eps = 0.01;
big = 1000;

// Derived values. Keep these in step with derived() in afo.py.
ankle_z = 0.3 * foot_length;
heel_depth = heel_width * 1.1;
ankle_depth = ankle_width * 0.85;
forefoot_depth = forefoot_width * 0.6;
forefoot_y = foot_length - heel_depth / 2 - forefoot_depth / 2;
calf_ratio = 0.85;  // calf depth / calf width
// Ramanujan ellipse perimeter, solved for the major axis.
calf_width = calf_circumference /
    (PI / 2 * (3 * (1 + calf_ratio) - sqrt((3 + calf_ratio) * (1 + 3 * calf_ratio))));
calf_depth = calf_width * calf_ratio;
slot_gap = 5;        // slot size along Y
slot_y = -11;        // slot center, just behind the anterior cut
slot_z_top = shell_height - 15 - strap_slot_width / 2;
slot_z_bottom = ankle_z + 20 + strap_slot_width / 2;

// A thin elliptical disk at height z.
module ring(w, d, z) {
    translate([0, 0, z]) linear_extrude(eps) scale([w / 2, d / 2]) circle(r = 1);
}

// An elliptical prism of height h, from z = 0.
module ellipse_prism(w, d, h) {
    scale([w / 2, d / 2, 1]) cylinder(r = 1, h = h);
}

// Leg body: heel -> ankle -> calf, grown by "off" on each side.
module leg(off, top) {
    hull() {
        ring(heel_width + 2 * off, heel_depth + 2 * off, 0);
        ring(ankle_width + 2 * off, ankle_depth + 2 * off, ankle_z);
    }
    hull() {
        ring(ankle_width + 2 * off, ankle_depth + 2 * off, ankle_z);
        ring(calf_width + 2 * off, calf_depth + 2 * off, top);
    }
}

// Foot outline (heel ellipse hulled to forefoot ellipse), height h.
module foot_outline(off, h) {
    hull() {
        ellipse_prism(heel_width + 2 * off, heel_depth + 2 * off, h);
        translate([0, forefoot_y, 0])
            ellipse_prism(forefoot_width + 2 * off, forefoot_depth + 2 * off, h);
    }
}

// Everything in front of the heel center (Y > 0).
module front_half() {
    translate([-big / 2, 0, -big / 2]) cube([big, big, big]);
}

module strap_slots() {
    if (strap_slot_count > 0)
        for (i = [0 : strap_slot_count - 1]) {
            z = strap_slot_count == 1
                ? slot_z_top
                : slot_z_top - i * (slot_z_top - slot_z_bottom) / (strap_slot_count - 1);
            translate([0, slot_y, z]) cube([big, slot_gap, strap_slot_width], center = true);
        }
}

module shell() {
    difference() {
        union() {
            leg(wall_thickness, shell_height);
            // Sole plate under the full foot.
            translate([0, 0, -wall_thickness]) foot_outline(wall_thickness, wall_thickness);
            // Foot side walls up to the trimline.
            intersection() {
                foot_outline(wall_thickness, trimline_height);
                front_half();
            }
        }
        // Leg cavity, open at the top.
        leg(0, shell_height + 1);
        // Foot cavity, open at the top.
        intersection() {
            foot_outline(0, big);
            front_half();
        }
        // Anterior cut above the trimline.
        translate([-big / 2, 0, trimline_height]) cube([big, big, big]);
        strap_slots();
    }
}

shell();
