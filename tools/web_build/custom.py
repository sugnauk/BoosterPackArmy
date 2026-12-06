# SCons options for the slim Godot 4.4.1 web export template (release, no threads).
#
#   scons platform=web target=template_release profile=<this file> [build_profile=tools/web_build/profile.gdbuild]
#
# Built by tools/web_build/build_template.sh and by CI (.github/workflows/pages.yml), which caches the result keyed on
# the Godot version + the hash of the build files. Each module below was checked against the game's scripts, scenes,
# data and assets (the reason is next to it). If the game starts using one that is off, switch it back on here.

# --- the build itself -----------------------------------------------------------------------------------------------
platform = "web"
target = "template_release"
production = "yes"
optimize = "size"
lto = "full"  # build_template.sh repeats lto=full on the command line: production=yes would reset it to "thin"
threads = "no"  # the "Web" preset exports with variant/thread_support=false (no SharedArrayBuffer / COOP headers)
debug_symbols = "no"

# --- engine features ------------------------------------------------------------------------------------------------
# 3D stays: the battlefield draws MultiMeshInstance3D armies, Terrain3D, Camera3D, lights and WorldEnvironment.
disable_3d = "no"
# Advanced GUI stays: ui_kit.gd themes PopupMenu / TextEdit and the settings use OptionButton (needs PopupMenu).
disable_advanced_gui = "no"
# Deprecated API stays compiled in: the scripts are not audited against it and the saving is small.
deprecated = "yes"

# --- modules the game uses ------------------------------------------------------------------------------------------
module_gdscript_enabled = "yes"
module_freetype_enabled = "yes"  # the woff2 pixel fonts (brotli=yes, the default, decodes woff2)
module_text_server_fb_enabled = "yes"  # Latin-only text; see text_server_adv below
module_svg_enabled = "yes"  # res://icon.svg is the project icon the template loads at start-up (raw SVG)
module_webp_enabled = "yes"  # every imported texture (.ctex) is stored as lossless WebP
module_noise_enabled = "yes"  # FastNoiseLite: deck_map.gd, terrain3d.gd
module_regex_enabled = "yes"  # RegEx: main.gd parses the ?demo=... query string

# --- modules switched off -------------------------------------------------------------------------------------------
# Complex text layout (HarfBuzz + ICU data, the largest single module). All game text is Latin (the only non-ASCII
# characters in data/ and scripts/ are · × • é á É Á), and ui_kit.gd already turns ligatures off.
module_text_server_adv_enabled = "no"
module_msdfgen_enabled = "no"  # no font is imported with multichannel_signed_distance_field

# Physics: no PhysicsBody / Area / CollisionShape / RayCast / space queries anywhere (the battle sim is its own code).
# project.godot selects the Dummy servers on web, so the stock template agrees and nothing warns at start-up.
module_godot_physics_2d_enabled = "no"
module_godot_physics_3d_enabled = "no"
module_jolt_physics_enabled = "no"
# Navigation: no NavigationAgent / NavigationServer / NavigationRegion (path finding is the sim's own).
module_navigation_enabled = "no"
module_csg_enabled = "no"
module_gridmap_enabled = "no"

# Audio: WAV (QOA-compressed on import) plus Ogg Vorbis for the long sounds in assets/audio/*.ogg (war cries,
# signals, loops; scripts/core/sound.gd). No MP3, video or interactive music.
module_ogg_enabled = "yes"
module_vorbis_enabled = "yes"
module_theora_enabled = "no"
module_minimp3_enabled = "no"
module_interactive_music_enabled = "no"

# Image formats only the editor's importers read; at runtime every texture is a .ctex (WebP) and the splash is a PNG.
module_jpg_enabled = "no"
module_bmp_enabled = "no"
module_tga_enabled = "no"
module_hdr_enabled = "no"
module_dds_enabled = "no"
module_ktx_enabled = "no"
module_tinyexr_enabled = "no"
module_basis_universal_enabled = "no"
module_astcenc_enabled = "no"
module_bcdec_enabled = "no"
module_betsy_enabled = "no"
module_cvtt_enabled = "no"
module_etcpak_enabled = "no"

# Model import / baking (editor-side; the units, props and king are the game's own .u3d / .p3d / .k3d formats).
module_gltf_enabled = "no"
module_fbx_enabled = "no"
module_meshoptimizer_enabled = "no"  # weather_fx.gd's SurfaceTool only builds ribbons (no LODs / simplify)
module_xatlas_unwrap_enabled = "no"
module_lightmapper_rd_enabled = "no"
module_raycast_enabled = "no"
module_vhacd_enabled = "no"
module_glslang_enabled = "no"

# Networking, XR, devices: none used (no HTTP, sockets, multiplayer, VR, camera; JavaScriptBridge is the platform's).
module_mbedtls_enabled = "no"  # core still builds the hashing it needs
module_enet_enabled = "no"
module_multiplayer_enabled = "no"
module_upnp_enabled = "no"
module_webrtc_enabled = "no"
module_websocket_enabled = "no"
module_jsonrpc_enabled = "no"
module_openxr_enabled = "no"
module_webxr_enabled = "no"
module_mobile_vr_enabled = "no"
module_camera_enabled = "no"
module_zip_enabled = "no"  # ZIPReader/ZIPPacker; .pck loading is core
module_mono_enabled = "no"
