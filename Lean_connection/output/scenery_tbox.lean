-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-11T01:23:33.991166
-- Mode: minimal
-- ====================================================================

namespace AutoTBox

-- Domain of Individuals
axiom Ind : Type

-- === TBox: Class Concepts ===
axiom Broken_Light_Sign : Ind → Prop
axiom Crossing : Ind → Prop
axiom Divider_Lane : Ind → Prop
axiom Driveable_Lane : Ind → Prop
axiom Geometry : Ind → Prop
axiom Line_Marker : Ind → Prop
axiom Pedestrian_Ford : Ind → Prop
axiom Urban_Road : Ind → Prop
axiom Vehicle_Traffic_Light : Ind → Prop
axiom Wait_Line : Ind → Prop
axiom Walkway : Ind → Prop

-- === TBox: Object Properties (Roles) ===
axiom connects : Ind → Ind → Prop
axiom hasGeometry : Ind → Ind → Prop
axiom has_road : Ind → Ind → Prop
axiom has_successor_lane : Ind → Ind → Prop
axiom is_in_proximity : Ind → Ind → Prop
axiom is_lane_left_of : Ind → Ind → Prop
axiom is_lane_parallel_to : Ind → Ind → Prop
axiom is_lane_right_of : Ind → Ind → Prop
axiom is_near : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfDisjoint : Ind → Ind → Prop
axiom sfIntersects : Ind → Ind → Prop
axiom sfOverlaps : Ind → Ind → Prop
axiom sfTouches : Ind → Ind → Prop
axiom sfWithin : Ind → Ind → Prop

-- === TBox Axioms ===

-- === ABox: Individuals ===
-- (No individuals defined)

-- === ABox Facts: Class Assertions ===

-- === ABox Facts: Object Property Assertions ===

end AutoTBox
