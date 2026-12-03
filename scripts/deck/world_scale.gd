class_name WorldScale
## The battlefield's one scale between the 2D sim and the 3D world. Every sim <-> world conversion reads U (DeckField,
## BattleCamera, UnitRender3D, AbilityFx, Terrain3D's callers); the models and props keep their own size in world units,
## so a smaller U spreads the same sim over more ground (the 3D soldiers stand further apart, big models stop
## overlapping) without touching the sim or its balance.

## sim px per world unit
const U := 11.5
## sim px per world unit for sprite art (billboards, sprite strips, their rings and shadows, hop heights): the sprites
## were drawn for 16, so they keep their size next to the 3D models whatever U is.
const ART := 16.0
