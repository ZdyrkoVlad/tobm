-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-12T17:10:36.259933
-- Mode: minimal
-- ====================================================================

namespace Accident_rear_end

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
axiom geometry1 : Ind
axiom geometry2 : Ind
axiom geometry3 : Ind
axiom geometry4 : Ind
axiom geometry5 : Ind
axiom lane1 : Ind
axiom lane2 : Ind
axiom lead_car : Ind
axiom rear_car : Ind
axiom road1 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_lead_car_Passenger_Car : Passenger_Car lead_car
axiom fact_type_geometry5_Geometry : Geometry geometry5
axiom fact_type_road1_Road : Road road1
axiom fact_type_rear_car_Passenger_Car : Passenger_Car rear_car
axiom fact_type_lane2_Lane : Lane lane2
axiom fact_type_geometry4_Geometry : Geometry geometry4
axiom fact_type_lane1_Lane : Lane lane1
axiom fact_type_geometry2_Geometry : Geometry geometry2
axiom fact_type_geometry3_Geometry : Geometry geometry3
axiom fact_type_geometry1_Geometry : Geometry geometry1

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_is_in_front_of_lead_car_rear_car : is_in_front_of lead_car rear_car
axiom fact_rel_is_near_lane1_road1 : is_near lane1 road1
axiom fact_rel_is_in_proximity_lead_car_lead_car : is_in_proximity lead_car lead_car
axiom fact_rel_has_small_distance_lead_car_rear_car : has_small_distance lead_car rear_car
axiom fact_rel_sfContains_road1_lane2 : sfContains road1 lane2
axiom fact_rel_is_in_proximity_lane2_lane2 : is_in_proximity lane2 lane2
axiom fact_rel_is_in_proximity_rear_car_lane1 : is_in_proximity rear_car lane1
axiom fact_rel_is_in_proximity_lane1_lane1 : is_in_proximity lane1 lane1
axiom fact_rel_sfContains_lane2_lane2 : sfContains lane2 lane2
axiom fact_rel_sfIntersects_lead_car_rear_car : sfIntersects lead_car rear_car
axiom fact_rel_is_behind_lane2_rear_car : is_behind lane2 rear_car
axiom fact_rel_is_in_proximity_lead_car_road1 : is_in_proximity lead_car road1
axiom fact_rel_is_near_lead_car_rear_car : is_near lead_car rear_car
axiom fact_rel_sfWithin_lane2_lane2 : sfWithin lane2 lane2
axiom fact_rel_sfOverlaps_rear_car_lane2 : sfOverlaps rear_car lane2
axiom fact_rel_sfIntersects_road1_lead_car : sfIntersects road1 lead_car
axiom fact_rel_sfWithin_lane1_lane1 : sfWithin lane1 lane1
axiom fact_rel_is_near_road1_lead_car : is_near road1 lead_car
axiom fact_rel_sfIntersects_lead_car_road1 : sfIntersects lead_car road1
axiom fact_rel_hasGeometry_road1_geometry1 : hasGeometry road1 geometry1
axiom fact_rel_sfContains_lane1_lane1 : sfContains lane1 lane1
axiom fact_rel_sfWithin_lead_car_road1 : sfWithin lead_car road1
axiom fact_rel_is_near_rear_car_rear_car : is_near rear_car rear_car
axiom fact_rel_sfIntersects_rear_car_lead_car : sfIntersects rear_car lead_car
axiom fact_rel_is_near_lead_car_road1 : is_near lead_car road1
axiom fact_rel_hasGeometry_lead_car_geometry4 : hasGeometry lead_car geometry4
axiom fact_rel_sfOverlaps_lane2_rear_car : sfOverlaps lane2 rear_car
axiom fact_rel_sfIntersects_lane1_lane2 : sfIntersects lane1 lane2
axiom fact_rel_is_near_lane1_lead_car : is_near lane1 lead_car
axiom fact_rel_is_behind_lane1_rear_car : is_behind lane1 rear_car
axiom fact_rel_sfContains_road1_lane1 : sfContains road1 lane1
axiom fact_rel_is_near_rear_car_road1 : is_near rear_car road1
axiom fact_rel_is_in_proximity_lane2_rear_car : is_in_proximity lane2 rear_car
axiom fact_rel_has_intersecting_path_rear_car_lead_car : has_intersecting_path rear_car lead_car
axiom fact_rel_sfContains_rear_car_rear_car : sfContains rear_car rear_car
axiom fact_rel_sfIntersects_lane2_lane1 : sfIntersects lane2 lane1
axiom fact_rel_sfOverlaps_rear_car_lane1 : sfOverlaps rear_car lane1
axiom fact_rel_is_in_proximity_lane2_road1 : is_in_proximity lane2 road1
axiom fact_rel_is_in_proximity_road1_lane1 : is_in_proximity road1 lane1
axiom fact_rel_is_near_lane2_lane1 : is_near lane2 lane1
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: lane1 is_near road1
theorem thm_assert_is_near_lane1_road1 : is_near lane1 road1 := by
  exact fact_rel_is_near_lane1_road1

-- Relation Assertion Check: lead_car is_in_proximity lead_car
theorem thm_assert_is_in_proximity_lead_car_lead_car : is_in_proximity lead_car lead_car := by
  exact fact_rel_is_in_proximity_lead_car_lead_car

-- Relation Assertion Check: road1 sfContains lane2
theorem thm_assert_sfContains_road1_lane2 : sfContains road1 lane2 := by
  exact fact_rel_sfContains_road1_lane2

-- Relation Assertion Check: lane2 is_in_proximity lane2
theorem thm_assert_is_in_proximity_lane2_lane2 : is_in_proximity lane2 lane2 := by
  exact fact_rel_is_in_proximity_lane2_lane2

-- Relation Assertion Check: rear_car is_in_proximity lane1
theorem thm_assert_is_in_proximity_rear_car_lane1 : is_in_proximity rear_car lane1 := by
  exact fact_rel_is_in_proximity_rear_car_lane1

-- Relation Assertion Check: lane1 is_in_proximity lane1
theorem thm_assert_is_in_proximity_lane1_lane1 : is_in_proximity lane1 lane1 := by
  exact fact_rel_is_in_proximity_lane1_lane1

end Accident_rear_end
