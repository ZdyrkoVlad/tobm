-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-13T21:29:42.997612
-- Mode: minimal
-- ====================================================================

namespace Accident_xcrossing

-- Domain of Individuals
axiom Ind : Type

-- === TBox: Class Concepts ===
axiom Bicycle : Ind → Prop
axiom Bicyclist : Ind → Prop
axiom Broken_Light_Sign : Ind → Prop
axiom Crossing : Ind → Prop
axiom Divider_Lane : Ind → Prop
axiom Driveable_Lane : Ind → Prop
axiom Geometry : Ind → Prop
axiom Line_Marker : Ind → Prop
axiom Passenger_Car : Ind → Prop
axiom Pedestrian : Ind → Prop
axiom Pedestrian_Ford : Ind → Prop
axiom Urban_Road : Ind → Prop
axiom Vehicle_Traffic_Light : Ind → Prop
axiom Wait_Line : Ind → Prop
axiom Walkway : Ind → Prop

-- === TBox: Object Properties (Roles) ===
axiom connects : Ind → Ind → Prop
axiom hasGeometry : Ind → Ind → Prop
axiom has_intersecting_path : Ind → Ind → Prop
axiom has_road : Ind → Ind → Prop
axiom has_small_distance : Ind → Ind → Prop
axiom has_successor_lane : Ind → Ind → Prop
axiom is_behind : Ind → Ind → Prop
axiom is_in_front_of : Ind → Ind → Prop
axiom is_in_proximity : Ind → Ind → Prop
axiom is_lane_left_of : Ind → Ind → Prop
axiom is_lane_parallel_to : Ind → Ind → Prop
axiom is_lane_right_of : Ind → Ind → Prop
axiom is_left_of : Ind → Ind → Prop
axiom is_near : Ind → Ind → Prop
axiom is_properly_left_of : Ind → Ind → Prop
axiom is_properly_right_of : Ind → Ind → Prop
axiom is_right_of : Ind → Ind → Prop
axiom sfContains : Ind → Ind → Prop
axiom sfDisjoint : Ind → Ind → Prop
axiom sfIntersects : Ind → Ind → Prop
axiom sfOverlaps : Ind → Ind → Prop
axiom sfTouches : Ind → Ind → Prop
axiom sfWithin : Ind → Ind → Prop

-- === TBox Axioms ===

-- === ABox: Individuals ===
axiom bicycle_1 : Ind
axiom bicycle_2 : Ind
axiom bicycle_3 : Ind
axiom bicyclist1 : Ind
axiom bicyclist2 : Ind
axiom bicyclist3 : Ind
axiom car1_east : Ind
axiom car2_north : Ind
axiom car3_west : Ind
axiom car4_south : Ind
axiom car5_tail : Ind
axiom crossing1 : Ind
axiom divider_lane1 : Ind
axiom divider_lane2 : Ind
axiom divider_lane3 : Ind
axiom divider_lane4 : Ind
axiom driveable_lane1 : Ind
axiom driveable_lane10 : Ind
axiom driveable_lane11 : Ind
axiom driveable_lane12 : Ind
axiom driveable_lane13 : Ind
axiom driveable_lane14 : Ind
axiom driveable_lane15 : Ind
axiom driveable_lane16 : Ind
axiom driveable_lane2 : Ind
axiom driveable_lane3 : Ind
axiom driveable_lane4 : Ind
axiom driveable_lane5 : Ind
axiom driveable_lane6 : Ind
axiom driveable_lane7 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_divider_lane4_Divider_Lane : Divider_Lane divider_lane4
axiom fact_type_bicycle_2_Bicycle : Bicycle bicycle_2
axiom fact_type_car1_east_Passenger_Car : Passenger_Car car1_east
axiom fact_type_driveable_lane3_Driveable_Lane : Driveable_Lane driveable_lane3
axiom fact_type_driveable_lane16_Driveable_Lane : Driveable_Lane driveable_lane16
axiom fact_type_driveable_lane10_Driveable_Lane : Driveable_Lane driveable_lane10
axiom fact_type_car4_south_Passenger_Car : Passenger_Car car4_south
axiom fact_type_car3_west_Passenger_Car : Passenger_Car car3_west
axiom fact_type_bicyclist2_Bicyclist : Bicyclist bicyclist2
axiom fact_type_bicyclist1_Bicyclist : Bicyclist bicyclist1
axiom fact_type_driveable_lane7_Driveable_Lane : Driveable_Lane driveable_lane7
axiom fact_type_driveable_lane2_Driveable_Lane : Driveable_Lane driveable_lane2
axiom fact_type_driveable_lane11_Driveable_Lane : Driveable_Lane driveable_lane11
axiom fact_type_driveable_lane4_Driveable_Lane : Driveable_Lane driveable_lane4
axiom fact_type_driveable_lane14_Driveable_Lane : Driveable_Lane driveable_lane14
axiom fact_type_bicycle_1_Bicycle : Bicycle bicycle_1
axiom fact_type_driveable_lane6_Driveable_Lane : Driveable_Lane driveable_lane6
axiom fact_type_driveable_lane1_Driveable_Lane : Driveable_Lane driveable_lane1
axiom fact_type_driveable_lane15_Driveable_Lane : Driveable_Lane driveable_lane15
axiom fact_type_driveable_lane13_Driveable_Lane : Driveable_Lane driveable_lane13
axiom fact_type_car2_north_Passenger_Car : Passenger_Car car2_north
axiom fact_type_crossing1_Crossing : Crossing crossing1
axiom fact_type_driveable_lane12_Driveable_Lane : Driveable_Lane driveable_lane12
axiom fact_type_driveable_lane5_Driveable_Lane : Driveable_Lane driveable_lane5
axiom fact_type_bicyclist3_Bicyclist : Bicyclist bicyclist3
axiom fact_type_bicycle_3_Bicycle : Bicycle bicycle_3
axiom fact_type_divider_lane2_Divider_Lane : Divider_Lane divider_lane2
axiom fact_type_divider_lane1_Divider_Lane : Divider_Lane divider_lane1
axiom fact_type_divider_lane3_Divider_Lane : Divider_Lane divider_lane3
axiom fact_type_car5_tail_Passenger_Car : Passenger_Car car5_tail

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_is_properly_right_of_bicyclist2_car3_west : is_properly_right_of bicyclist2 car3_west
axiom fact_rel_is_near_driveable_lane7_driveable_lane6 : is_near driveable_lane7 driveable_lane6
axiom fact_rel_is_lane_parallel_to_driveable_lane15_divider_lane4 : is_lane_parallel_to driveable_lane15 divider_lane4
axiom fact_rel_is_lane_parallel_to_divider_lane3_driveable_lane11 : is_lane_parallel_to divider_lane3 driveable_lane11
axiom fact_rel_is_left_of_divider_lane3_bicyclist1 : is_left_of divider_lane3 bicyclist1
axiom fact_rel_sfDisjoint_bicycle_1_driveable_lane5 : sfDisjoint bicycle_1 driveable_lane5
axiom fact_rel_sfDisjoint_divider_lane1_driveable_lane11 : sfDisjoint divider_lane1 driveable_lane11
axiom fact_rel_sfWithin_bicyclist3_driveable_lane5 : sfWithin bicyclist3 driveable_lane5
axiom fact_rel_is_properly_right_of_bicycle_3_car4_south : is_properly_right_of bicycle_3 car4_south
axiom fact_rel_is_behind_driveable_lane15_car2_north : is_behind driveable_lane15 car2_north
axiom fact_rel_sfDisjoint_divider_lane3_divider_lane1 : sfDisjoint divider_lane3 divider_lane1
axiom fact_rel_sfDisjoint_car4_south_driveable_lane6 : sfDisjoint car4_south driveable_lane6
axiom fact_rel_is_near_driveable_lane16_driveable_lane16 : is_near driveable_lane16 driveable_lane16
axiom fact_rel_is_near_crossing1_crossing1 : is_near crossing1 crossing1
axiom fact_rel_sfDisjoint_driveable_lane10_driveable_lane11 : sfDisjoint driveable_lane10 driveable_lane11
axiom fact_rel_sfIntersects_car4_south_car4_south : sfIntersects car4_south car4_south
axiom fact_rel_sfContains_driveable_lane16_driveable_lane16 : sfContains driveable_lane16 driveable_lane16
axiom fact_rel_is_lane_parallel_to_driveable_lane13_divider_lane2 : is_lane_parallel_to driveable_lane13 divider_lane2
axiom fact_rel_is_lane_left_of_driveable_lane16_driveable_lane1 : is_lane_left_of driveable_lane16 driveable_lane1
axiom fact_rel_is_in_proximity_divider_lane3_bicycle_1 : is_in_proximity divider_lane3 bicycle_1
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: driveable_lane1 is_near walkway10
theorem thm_assert_is_near_driveable_lane1_walkway10 : is_near driveable_lane1 walkway10 := by
  exact fact_rel_is_near_driveable_lane1_walkway10

-- Relation Assertion Check: driveable_lane12 is_in_proximity urban_road3
theorem thm_assert_is_in_proximity_driveable_lane12_urban_road3 : is_in_proximity driveable_lane12 urban_road3 := by
  exact fact_rel_is_in_proximity_driveable_lane12_urban_road3

-- Relation Assertion Check: pedestrian_ford7 is_in_proximity walkway5
theorem thm_assert_is_in_proximity_pedestrian_ford7_walkway5 : is_in_proximity pedestrian_ford7 walkway5 := by
  exact fact_rel_is_in_proximity_pedestrian_ford7_walkway5

-- Relation Assertion Check: urban_road3 is_in_proximity walkway12
theorem thm_assert_is_in_proximity_urban_road3_walkway12 : is_in_proximity urban_road3 walkway12 := by
  exact fact_rel_is_in_proximity_urban_road3_walkway12

-- Relation Assertion Check: wait_line5 is_near car1_east
theorem thm_assert_is_near_wait_line5_car1_east : is_near wait_line5 car1_east := by
  exact fact_rel_is_near_wait_line5_car1_east

-- Relation Assertion Check: walkway3 is_near crossing1
theorem thm_assert_is_near_walkway3_crossing1 : is_near walkway3 crossing1 := by
  exact fact_rel_is_near_walkway3_crossing1

end Accident_xcrossing
