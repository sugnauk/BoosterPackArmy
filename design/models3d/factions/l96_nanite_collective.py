"""L96 Nanite Collective (a nanite foundry): violet machines that build more machines.
Swarms of self-replicating crawler bots, slim enforcer walkers with a glowing blade and
gun arm, assembler drones with manipulator arms and welding torches, a mast relay drone,
a blob-turreted battle tank with a triple cannon, and a gun drone."""

PALETTE_EXTRA = {"b85_nc_violet": "#8d59c6", "b85_nc_violet_dark": "#3d2359", "b85_nc_violet_light": "#d7b9f7",
                 "b85_nc_silver": "#a6a2b8"}
SHADE_EXTRA = {"b85_nc_violet": "b85_nc_violet_dark", "b85_nc_violet_dark": "black",
               "b85_nc_violet_light": "b85_nc_violet", "b85_nc_silver": "b85_nc_violet_dark"}
P, PD, S = "b85_nc_violet", "b85_nc_violet_dark", "b85_nc_silver"

FACTION = {
    "id": "nanite_collective", "level": 96, "age": 9, "name": "Nanite Collective",
    "style": {"glow": "glow_violet", "flag": P},
    "units": {
        "self_replicating_machines": {
            "name": "Self-Replicating Machines", "role": "Swarm infantry", "type": "b85_beast",
            "default_scale": 1.0, "beast": {"kind": "b85_crawler", "coat": S, "mane": PD}, "glow": "glow_violet"},
        "nanite_collective_enforcers": {
            "name": "Nanite Collective Enforcers", "role": "Combat robot", "type": "b85_mech",
            "mech_style": "enforcer", "body": P, "body2": S, "glow": "glow_violet"},
        "assembler_drones": {
            "name": "Assembler Drones", "role": "Support drone", "type": "b85_drone", "drone_style": "assembler",
            "body": S, "body2": PD, "glow": "glow_violet"},
        "nanite_collective_relay_drone": {
            "name": "Nanite Collective Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay_mast", "body": P, "body2": S, "glow": "glow_violet"},
        "nanite_collective_battle_tank": {
            "name": "Nanite Collective Battle Tank", "role": "Armoured vehicle", "type": "b85_tank",
            "tank_style": "nanite", "body": P, "body2": PD, "glow": "glow_violet"},
        "gun_drone": {
            "name": "Gun Drone", "role": "Combat drone", "type": "b85_drone", "drone_style": "gun",
            "body": PD, "body2": S, "glow": "glow_violet"},
    },
}
