# V6 exact geometry and ordinary gameplay QA

Static source scan uses actual imported GLB geometry and retained native triangles; source attribution, occurrence and reachable-view ray evidence, not an image-based guess. Build the four tools and glTF validator in this directory:

```sh
c++ -O3 -std=c++17 overlap_bvh.cpp -o overlap-bvh
c++ -O3 -std=c++17 overlap_visibility.cpp -o overlap-visibility
c++ -O3 -std=c++17 pair_dump.cpp -o pair-dump
c++ -O3 -std=c++17 same_material_visibility.cpp -o same-material-visibility
npm ci
./run_full_static.sh AUTHORED_ROOT SOURCE_ROOT GARDEN_ROUTE_JSON STATIC_OUT
./run_final_same_material.sh AUTHORED_ROOT STATIC_OUT SAME_MATERIAL_OUT
```

The same-material gate compares actual source appearance (base color/UV, texture channels, shading normals) and reachable eye witness before deciding significance. Different material P0 and actual meaningful same-material direct overlap are distinct. Finite sampled occlusion or microscopically subpixel geometry is not a guarantee of all pixels. Inspect actual ordinary browser photo evidence before release.

`v6_field_walk.py` uses ordinary no-query URL and trusted browser controls, actual local diagnostic non-musical file input, 600 seconds foreground and public routes, portrait touch-emulation. On exact final runtime recompute public route from final world bytes (the runtime removes people). Physical iPhone/Safari and user's computer are separate tests. Browser engine via Python Playwright; provide own Chromium executable path, not an external website for generated files.
