-- ====================================================================
-- Lean 4 Formalization of Ontology
-- Generated on: 2026-09-13T21:56:47.185882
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
axiom driveable_lane8 : Ind
axiom driveable_lane9 : Ind
axiom geometry1 : Ind
axiom geometry10 : Ind
axiom geometry11 : Ind
axiom geometry12 : Ind
axiom geometry13 : Ind
axiom geometry14 : Ind
axiom geometry15 : Ind
axiom geometry16 : Ind
axiom geometry17 : Ind
axiom geometry18 : Ind
axiom geometry19 : Ind
axiom geometry2 : Ind
axiom geometry20 : Ind
axiom geometry21 : Ind
axiom geometry22 : Ind
axiom geometry23 : Ind
axiom geometry24 : Ind
axiom geometry25 : Ind

-- === ABox Facts: Class Assertions ===
axiom fact_type_driveable_lane9_Driveable_Lane : Driveable_Lane driveable_lane9
axiom fact_type_bicycle_1_Bicycle : Bicycle bicycle_1
axiom fact_type_geometry16_Geometry : Geometry geometry16
axiom fact_type_geometry11_Geometry : Geometry geometry11
axiom fact_type_driveable_lane3_Driveable_Lane : Driveable_Lane driveable_lane3
axiom fact_type_geometry24_Geometry : Geometry geometry24
axiom fact_type_geometry22_Geometry : Geometry geometry22
axiom fact_type_driveable_lane6_Driveable_Lane : Driveable_Lane driveable_lane6
axiom fact_type_geometry25_Geometry : Geometry geometry25
axiom fact_type_geometry20_Geometry : Geometry geometry20
axiom fact_type_bicycle_3_Bicycle : Bicycle bicycle_3
axiom fact_type_driveable_lane8_Driveable_Lane : Driveable_Lane driveable_lane8
axiom fact_type_crossing1_Crossing : Crossing crossing1
axiom fact_type_geometry18_Geometry : Geometry geometry18
axiom fact_type_geometry13_Geometry : Geometry geometry13
axiom fact_type_divider_lane2_Divider_Lane : Divider_Lane divider_lane2
axiom fact_type_bicyclist1_Bicyclist : Bicyclist bicyclist1
axiom fact_type_driveable_lane4_Driveable_Lane : Driveable_Lane driveable_lane4
axiom fact_type_geometry15_Geometry : Geometry geometry15
axiom fact_type_bicyclist3_Bicyclist : Bicyclist bicyclist3
axiom fact_type_driveable_lane12_Driveable_Lane : Driveable_Lane driveable_lane12
axiom fact_type_car3_west_Passenger_Car : Passenger_Car car3_west
axiom fact_type_car2_north_Passenger_Car : Passenger_Car car2_north
axiom fact_type_geometry12_Geometry : Geometry geometry12
axiom fact_type_geometry23_Geometry : Geometry geometry23
axiom fact_type_car5_tail_Passenger_Car : Passenger_Car car5_tail
axiom fact_type_geometry21_Geometry : Geometry geometry21
axiom fact_type_divider_lane1_Divider_Lane : Divider_Lane divider_lane1
axiom fact_type_driveable_lane10_Driveable_Lane : Driveable_Lane driveable_lane10
axiom fact_type_driveable_lane15_Driveable_Lane : Driveable_Lane driveable_lane15
axiom fact_type_geometry17_Geometry : Geometry geometry17
axiom fact_type_driveable_lane13_Driveable_Lane : Driveable_Lane driveable_lane13
axiom fact_type_driveable_lane1_Driveable_Lane : Driveable_Lane driveable_lane1
axiom fact_type_driveable_lane7_Driveable_Lane : Driveable_Lane driveable_lane7
axiom fact_type_divider_lane4_Divider_Lane : Divider_Lane divider_lane4
axiom fact_type_bicyclist2_Bicyclist : Bicyclist bicyclist2
axiom fact_type_driveable_lane14_Driveable_Lane : Driveable_Lane driveable_lane14
axiom fact_type_driveable_lane2_Driveable_Lane : Driveable_Lane driveable_lane2
axiom fact_type_driveable_lane5_Driveable_Lane : Driveable_Lane driveable_lane5
axiom fact_type_car1_east_Passenger_Car : Passenger_Car car1_east
axiom fact_type_divider_lane3_Divider_Lane : Divider_Lane divider_lane3
axiom fact_type_bicycle_2_Bicycle : Bicycle bicycle_2
axiom fact_type_car4_south_Passenger_Car : Passenger_Car car4_south
axiom fact_type_geometry2_Geometry : Geometry geometry2
axiom fact_type_driveable_lane16_Driveable_Lane : Driveable_Lane driveable_lane16
axiom fact_type_geometry1_Geometry : Geometry geometry1
axiom fact_type_geometry10_Geometry : Geometry geometry10
axiom fact_type_geometry14_Geometry : Geometry geometry14
axiom fact_type_driveable_lane11_Driveable_Lane : Driveable_Lane driveable_lane11
axiom fact_type_geometry19_Geometry : Geometry geometry19

-- === ABox Facts: Object Property Assertions ===
axiom fact_rel_is_lane_right_of_driveable_lane14_driveable_lane9 : is_lane_right_of driveable_lane14 driveable_lane9
axiom fact_rel_is_near_divider_lane2_car4_south : is_near divider_lane2 car4_south
axiom fact_rel_sfDisjoint_driveable_lane16_driveable_lane8 : sfDisjoint driveable_lane16 driveable_lane8
axiom fact_rel_is_in_front_of_driveable_lane8_car4_south : is_in_front_of driveable_lane8 car4_south
axiom fact_rel_is_lane_right_of_driveable_lane15_driveable_lane10 : is_lane_right_of driveable_lane15 driveable_lane10
axiom fact_rel_is_right_of_driveable_lane3_car2_north : is_right_of driveable_lane3 car2_north
axiom fact_rel_sfDisjoint_divider_lane2_driveable_lane15 : sfDisjoint divider_lane2 driveable_lane15
axiom fact_rel_sfDisjoint_driveable_lane8_car1_east : sfDisjoint driveable_lane8 car1_east
axiom fact_rel_is_in_proximity_crossing1_driveable_lane5 : is_in_proximity crossing1 driveable_lane5
axiom fact_rel_is_lane_parallel_to_driveable_lane6_driveable_lane15 : is_lane_parallel_to driveable_lane6 driveable_lane15
axiom fact_rel_is_lane_parallel_to_driveable_lane16_driveable_lane7 : is_lane_parallel_to driveable_lane16 driveable_lane7
axiom fact_rel_is_lane_parallel_to_divider_lane3_driveable_lane4 : is_lane_parallel_to divider_lane3 driveable_lane4
axiom fact_rel_is_in_proximity_car3_west_divider_lane1 : is_in_proximity car3_west divider_lane1
axiom fact_rel_is_in_proximity_divider_lane3_driveable_lane9 : is_in_proximity divider_lane3 driveable_lane9
axiom fact_rel_sfIntersects_driveable_lane14_crossing1 : sfIntersects driveable_lane14 crossing1
axiom fact_rel_is_lane_left_of_driveable_lane16_driveable_lane1 : is_lane_left_of driveable_lane16 driveable_lane1
axiom fact_rel_sfDisjoint_driveable_lane7_driveable_lane15 : sfDisjoint driveable_lane7 driveable_lane15
axiom fact_rel_sfDisjoint_divider_lane1_driveable_lane16 : sfDisjoint divider_lane1 driveable_lane16
axiom fact_rel_sfIntersects_car1_east_driveable_lane10 : sfIntersects car1_east driveable_lane10
axiom fact_rel_sfDisjoint_divider_lane2_bicycle_2 : sfDisjoint divider_lane2 bicycle_2
axiom fact_rel_is_lane_left_of_driveable_lane7_driveable_lane10 : is_lane_left_of driveable_lane7 driveable_lane10
axiom fact_rel_is_in_proximity_driveable_lane11_driveable_lane12 : is_in_proximity driveable_lane11 driveable_lane12
axiom fact_rel_has_successor_lane_driveable_lane5_driveable_lane16 : has_successor_lane driveable_lane5 driveable_lane16
axiom fact_rel_is_near_driveable_lane6_divider_lane2 : is_near driveable_lane6 divider_lane2
axiom fact_rel_is_right_of_divider_lane1_car2_north : is_right_of divider_lane1 car2_north
axiom fact_rel_sfDisjoint_driveable_lane13_driveable_lane11 : sfDisjoint driveable_lane13 driveable_lane11
axiom fact_rel_is_near_driveable_lane15_divider_lane4 : is_near driveable_lane15 divider_lane4
axiom fact_rel_sfContains_driveable_lane14_driveable_lane14 : sfContains driveable_lane14 driveable_lane14
axiom fact_rel_sfDisjoint_driveable_lane7_bicycle_2 : sfDisjoint driveable_lane7 bicycle_2
axiom fact_rel_sfTouches_driveable_lane6_crossing1 : sfTouches driveable_lane6 crossing1
axiom fact_rel_sfDisjoint_driveable_lane4_bicycle_2 : sfDisjoint driveable_lane4 bicycle_2
axiom fact_rel_sfTouches_driveable_lane1_crossing1 : sfTouches driveable_lane1 crossing1
axiom fact_rel_sfTouches_crossing1_driveable_lane15 : sfTouches crossing1 driveable_lane15
axiom fact_rel_sfTouches_driveable_lane12_driveable_lane11 : sfTouches driveable_lane12 driveable_lane11
axiom fact_rel_is_near_car1_east_driveable_lane10 : is_near car1_east driveable_lane10
axiom fact_rel_is_lane_left_of_driveable_lane3_driveable_lane6 : is_lane_left_of driveable_lane3 driveable_lane6
axiom fact_rel_is_lane_right_of_driveable_lane15_driveable_lane11 : is_lane_right_of driveable_lane15 driveable_lane11
axiom fact_rel_is_properly_right_of_bicycle_1_car5_tail : is_properly_right_of bicycle_1 car5_tail
axiom fact_rel_sfDisjoint_driveable_lane8_driveable_lane11 : sfDisjoint driveable_lane8 driveable_lane11
axiom fact_rel_is_in_front_of_driveable_lane1_bicycle_2 : is_in_front_of driveable_lane1 bicycle_2
axiom fact_rel_sfDisjoint_driveable_lane11_car4_south : sfDisjoint driveable_lane11 car4_south
axiom fact_rel_is_in_proximity_driveable_lane4_driveable_lane16 : is_in_proximity driveable_lane4 driveable_lane16
axiom fact_rel_is_near_car1_east_car1_east : is_near car1_east car1_east
axiom fact_rel_is_in_front_of_driveable_lane12_car2_north : is_in_front_of driveable_lane12 car2_north
axiom fact_rel_is_near_divider_lane3_crossing1 : is_near divider_lane3 crossing1
axiom fact_rel_sfDisjoint_car4_south_driveable_lane1 : sfDisjoint car4_south driveable_lane1
axiom fact_rel_is_in_proximity_driveable_lane5_driveable_lane10 : is_in_proximity driveable_lane5 driveable_lane10
axiom fact_rel_is_near_driveable_lane16_driveable_lane15 : is_near driveable_lane16 driveable_lane15
axiom fact_rel_is_in_proximity_driveable_lane15_divider_lane1 : is_in_proximity driveable_lane15 divider_lane1
axiom fact_rel_sfDisjoint_car2_north_driveable_lane10 : sfDisjoint car2_north driveable_lane10
-- [Truncated remaining facts]

-- === Entailment Queries / Theorems ===
-- Relation Assertion Check: divider_lane2 is_near car4_south
theorem thm_assert_is_near_divider_lane2_car4_south : is_near divider_lane2 car4_south := by
  exact fact_rel_is_near_divider_lane2_car4_south

-- Relation Assertion Check: crossing1 is_in_proximity driveable_lane5
theorem thm_assert_is_in_proximity_crossing1_driveable_lane5 : is_in_proximity crossing1 driveable_lane5 := by
  exact fact_rel_is_in_proximity_crossing1_driveable_lane5

-- Relation Assertion Check: car3_west is_in_proximity divider_lane1
theorem thm_assert_is_in_proximity_car3_west_divider_lane1 : is_in_proximity car3_west divider_lane1 := by
  exact fact_rel_is_in_proximity_car3_west_divider_lane1

-- Relation Assertion Check: divider_lane3 is_in_proximity driveable_lane9
theorem thm_assert_is_in_proximity_divider_lane3_driveable_lane9 : is_in_proximity divider_lane3 driveable_lane9 := by
  exact fact_rel_is_in_proximity_divider_lane3_driveable_lane9

-- Relation Assertion Check: driveable_lane14 sfIntersects crossing1
theorem thm_assert_sfIntersects_driveable_lane14_crossing1 : sfIntersects driveable_lane14 crossing1 := by
  exact fact_rel_sfIntersects_driveable_lane14_crossing1

-- Relation Assertion Check: driveable_lane16 is_lane_left_of driveable_lane1
theorem thm_assert_is_lane_left_of_driveable_lane16_driveable_lane1 : is_lane_left_of driveable_lane16 driveable_lane1 := by
  exact fact_rel_is_lane_left_of_driveable_lane16_driveable_lane1

end Accident_xcrossing
