"""
accident_model.py - Custom simulation motion models for deterministic accident scenarios.
Defines kinematics for Passenger_Car and Pedestrian in pyauto.
"""

import math
import owlready2
from shapely.affinity import translate

from pyauto import auto
from pyauto.extras.physics.dynamical_object import Dynamical_Object

l4_de = auto.world.get_ontology(auto.Ontology.L4_DE.value)
l4_co = auto.world.get_ontology(auto.Ontology.L4_Core.value)


with l4_de:
    class Passenger_Car(Dynamical_Object):
        def simulate(self, mapping: dict[owlready2.NamedIndividual, owlready2.NamedIndividual], delta_t: float | int = 0):
            vx = self.has_velocity_x if self.has_velocity_x is not None else 0.0
            vy = self.has_velocity_y if self.has_velocity_y is not None else 0.0
            new_self = mapping[self]
            new_self.set_velocity(vx, vy)
            new_self.has_yaw = self.has_yaw
            new_self.has_speed = self.has_speed
            new_self.has_height = self.has_height
            new_self.has_length = self.has_length
            new_self.has_width = self.has_width
            geom = self.get_geometry()
            if geom is not None and hasattr(new_self, "hasGeometry") and len(new_self.hasGeometry) > 0:
                new_geo = translate(geom, xoff=vx * delta_t, yoff=vy * delta_t)
                new_self.hasGeometry[0].asWKT = [new_geo.wkt]

    class Bicyclist(Dynamical_Object):
        def simulate(self, mapping: dict[owlready2.NamedIndividual, owlready2.NamedIndividual], delta_t: float | int = 0):
            vx = self.has_velocity_x if self.has_velocity_x is not None else 0.0
            vy = self.has_velocity_y if self.has_velocity_y is not None else 0.0
            new_self = mapping[self]
            new_self.set_velocity(vx, vy)
            new_self.has_yaw = self.has_yaw
            new_self.has_speed = self.has_speed
            new_self.has_height = self.has_height
            new_self.has_length = self.has_length
            new_self.has_width = self.has_width
            geom = self.get_geometry()
            if geom is not None and hasattr(new_self, "hasGeometry") and len(new_self.hasGeometry) > 0:
                new_geo = translate(geom, xoff=vx * delta_t, yoff=vy * delta_t)
                new_self.hasGeometry[0].asWKT = [new_geo.wkt]

    class Bicycle(Dynamical_Object):
        def simulate(self, mapping: dict[owlready2.NamedIndividual, owlready2.NamedIndividual], delta_t: float | int = 0):
            vx = self.has_velocity_x if self.has_velocity_x is not None else 0.0
            vy = self.has_velocity_y if self.has_velocity_y is not None else 0.0
            new_self = mapping[self]
            new_self.set_velocity(vx, vy)
            new_self.has_yaw = self.has_yaw
            new_self.has_speed = self.has_speed
            new_self.has_height = self.has_height
            new_self.has_length = self.has_length
            new_self.has_width = self.has_width
            geom = self.get_geometry()
            if geom is not None and hasattr(new_self, "hasGeometry") and len(new_self.hasGeometry) > 0:
                new_geo = translate(geom, xoff=vx * delta_t, yoff=vy * delta_t)
                new_self.hasGeometry[0].asWKT = [new_geo.wkt]


with l4_co:
    class Pedestrian(Dynamical_Object):
        def simulate(self, mapping: dict[owlready2.NamedIndividual, owlready2.NamedIndividual], delta_t: float | int = 0):
            vx = self.has_velocity_x if self.has_velocity_x is not None else 0.0
            vy = self.has_velocity_y if self.has_velocity_y is not None else 0.0
            new_self = mapping[self]
            new_self.set_velocity(vx, vy)
            new_self.has_yaw = self.has_yaw
            new_self.has_speed = self.has_speed
            new_self.has_height = self.has_height
            new_self.has_length = self.has_length
            new_self.has_width = self.has_width
            geom = self.get_geometry()
            if geom is not None and hasattr(new_self, "hasGeometry") and len(new_self.hasGeometry) > 0:
                new_geo = translate(geom, xoff=vx * delta_t, yoff=vy * delta_t)
                new_self.hasGeometry[0].asWKT = [new_geo.wkt]
