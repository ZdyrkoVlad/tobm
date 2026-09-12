-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-12T16:47:05.675633
-- Mode: minimal
-- ====================================================================

namespace Accident_head_on

-- Domain of Individuals
axiom Ind : Type

-- === TBox: Class Concepts ===
axiom Geometry : Ind → Prop
axiom Lane : Ind → Prop
axiom Passenger_Car : Ind → Prop
axiom Road : Ind → Prop

-- === TBox: Object Properties (Roles) ===
axiom hasGeometry : Ind → Ind → Prop
axiom has_intersecting_path : Ind → Ind → Prop
axiom has_road : Ind → Ind → Prop
axiom has_small_distance : Ind → Ind → Prop
axiom is_behind : Ind → Ind → Prop
axiom is_in_front_of : Ind → Ind → Prop
axiom is_in_proximity : Ind → Ind → Prop
axiom is_left_of : Ind → Ind → Prop
axiom is_near : Ind → Ind → Prop
axiom is_right_of : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfIntersects : Ind → Ind → Prop
axiom sfOverlaps : Ind → Ind → Prop
axiom sfTouches : Ind → Ind → Prop
axiom sfWithin : Ind → Ind → Prop

-- === TBox Axioms ===

-- === ABox: Individuals ===
axiom car1 : Ind
axiom car2 : Ind
axiom geometry1 : Ind
axiom geometry2 : Ind
axiom geometry3 : Ind
axiom geometry4 : Ind
axiom geometry5 : Ind
axiom lane1 : Ind
axiom lane2 : Ind
axiom road1 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_geometry5_Geometry : Geometry geometry5
axiom fact_type_car1_Passenger_Car : Passenger_Car car1
axiom fact_type_car2_Passenger_Car : Passenger_Car car2
axiom fact_type_road1_Road : Road road1
axiom fact_type_geometry1_Geometry : Geometry geometry1
axiom fact_type_geometry4_Geometry : Geometry geometry4
axiom fact_type_geometry2_Geometry : Geometry geometry2
axiom fact_type_geometry3_Geometry : Geometry geometry3
axiom fact_type_lane2_Lane : Lane lane2
axiom fact_type_lane1_Lane : Lane lane1

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_sfIntersects_lane2_lane1 : sfIntersects lane2 lane1
axiom fact_rel_is_near_car1_lane2 : is_near car1 lane2
axiom fact_rel_is_near_road1_lane2 : is_near road1 lane2
axiom fact_rel_sfIntersects_lane2_road1 : sfIntersects lane2 road1
axiom fact_rel_is_in_proximity_road1_road1 : is_in_proximity road1 road1
axiom fact_rel_sfOverlaps_lane1_car1 : sfOverlaps lane1 car1
axiom fact_rel_has_intersecting_path_car2_car1 : has_intersecting_path car2 car1
axiom fact_rel_is_in_proximity_lane1_road1 : is_in_proximity lane1 road1
axiom fact_rel_sfWithin_lane1_road1 : sfWithin lane1 road1
axiom fact_rel_is_near_road1_car2 : is_near road1 car2
axiom fact_rel_sfContains_road1_lane2 : sfContains road1 lane2
axiom fact_rel_is_near_lane1_car2 : is_near lane1 car2
axiom fact_rel_is_in_proximity_road1_car1 : is_in_proximity road1 car1
axiom fact_rel_is_in_proximity_lane1_car1 : is_in_proximity lane1 car1
axiom fact_rel_sfIntersects_car2_road1 : sfIntersects car2 road1
axiom fact_rel_sfIntersects_road1_lane2 : sfIntersects road1 lane2
axiom fact_rel_is_near_car1_car1 : is_near car1 car1
axiom fact_rel_is_in_proximity_lane2_lane1 : is_in_proximity lane2 lane1
axiom fact_rel_sfIntersects_road1_car2 : sfIntersects road1 car2
axiom fact_rel_sfContains_road1_car1 : sfContains road1 car1
axiom fact_rel_is_near_lane2_road1 : is_near lane2 road1
axiom fact_rel_sfIntersects_car1_road1 : sfIntersects car1 road1
axiom fact_rel_sfWithin_car2_road1 : sfWithin car2 road1
axiom fact_rel_is_in_proximity_car1_lane1 : is_in_proximity car1 lane1
axiom fact_rel_hasGeometry_lane1_geometry2 : hasGeometry lane1 geometry2
axiom fact_rel_is_near_lane2_car1 : is_near lane2 car1
axiom fact_rel_is_in_proximity_road1_lane2 : is_in_proximity road1 lane2
axiom fact_rel_sfOverlaps_lane1_car2 : sfOverlaps lane1 car2
axiom fact_rel_is_near_car2_road1 : is_near car2 road1
axiom fact_rel_is_in_proximity_lane1_lane2 : is_in_proximity lane1 lane2
axiom fact_rel_hasGeometry_lane2_geometry3 : hasGeometry lane2 geometry3
axiom fact_rel_is_behind_lane1_car1 : is_behind lane1 car1
axiom fact_rel_is_in_proximity_car1_road1 : is_in_proximity car1 road1
axiom fact_rel_sfOverlaps_car1_lane1 : sfOverlaps car1 lane1
axiom fact_rel_is_in_proximity_road1_car2 : is_in_proximity road1 car2
axiom fact_rel_is_near_car2_car1 : is_near car2 car1
axiom fact_rel_is_in_proximity_lane1_car2 : is_in_proximity lane1 car2
axiom fact_rel_is_near_lane1_lane1 : is_near lane1 lane1
axiom fact_rel_is_right_of_lane2_car1 : is_right_of lane2 car1
axiom fact_rel_sfWithin_car1_road1 : sfWithin car1 road1
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: lane2 sfIntersects lane1
theorem thm_assert_sfIntersects_lane2_lane1 : sfIntersects lane2 lane1 := by
  exact fact_rel_sfIntersects_lane2_lane1

-- Relation Assertion Check: car1 is_near lane2
theorem thm_assert_is_near_car1_lane2 : is_near car1 lane2 := by
  exact fact_rel_is_near_car1_lane2

-- Relation Assertion Check: road1 is_near lane2
theorem thm_assert_is_near_road1_lane2 : is_near road1 lane2 := by
  exact fact_rel_is_near_road1_lane2

-- Relation Assertion Check: lane2 sfIntersects road1
theorem thm_assert_sfIntersects_lane2_road1 : sfIntersects lane2 road1 := by
  exact fact_rel_sfIntersects_lane2_road1

-- Relation Assertion Check: road1 is_in_proximity road1
theorem thm_assert_is_in_proximity_road1_road1 : is_in_proximity road1 road1 := by
  exact fact_rel_is_in_proximity_road1_road1

-- Relation Assertion Check: lane1 is_in_proximity road1
theorem thm_assert_is_in_proximity_lane1_road1 : is_in_proximity lane1 road1 := by
  exact fact_rel_is_in_proximity_lane1_road1

end Accident_head_on
