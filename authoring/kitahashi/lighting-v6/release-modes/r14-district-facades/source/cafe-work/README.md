# Original Showa kissaten Komorebi / arch-store
A complete original replacement for the blurry low-poly café in Yomichi. The old glTF had one texture atlas; the replacement uses separate material primitives and authored real-world UVs.
## Reference research (not incorporated as art)
- The 2002 Architectural Review Pet Architecture project, p.42, surveyed a narrow Tokyo coffee shop with a street-level orange awning and advertising sign: https://www.usmodernist.org/ARUK/ARUK-2002-09.pdf
- Japanese Ministry of Health, Labour and Welfare, life hygiene industry business case collection, 2021, p.49, a coffee shop established 1975 with canopy and glazed wood-framed entrance: https://www.mhlw.go.jp/content/001297448.pdf
- Japan National Small- and Medium-Sized Business design award 2016, p.4, early-Showa building reused as coffee shop, historic wood/glass entry and striped awning: https://award.jnsca.jp/past2016/2016_files/053_kenchiku.pdf
- Kyoto streetscape guidelines: exterior materials should suit historical streets, including timber, lime plaster, earthen walls, stone: https://www.city.kyoto.lg.jp/tokei/cmsfiles/contents/0000281/281294/guideline_zentai20230406.pdf
## Materials and rights
All 7 used scan assets are confirmed public CC0 Poly Haven pages. Full hashes/download URLs in out-final/sources.json. Rough Linen was unlocked by the community on 2025-09-05, Japanese Cedar Planks on 2026-08-11. Metal Plate 02 is public; no gated asset from prototype remains. Photo textures were resampled to max 1024 and conservatively tinted (linen: red color preserving scanned luminance; metal: desaturated luminance). Diffuse, GL normal, ARM channels preserve original PBR map semantics. The source photos are not baked-light atlases. UV tiling uses measured size of each photo. Lettering and signs are original invented business name and 2004 fictional menu, not copied real brand. Noto CJK font, SIL Open Font License, rendered into signs without bundling the font.
## Reproduce
Run Python in cafe-work:
python build_cafe.py --scans ../facade-scans --metal ../kiosk-work/source-scans --linen scans --out out-final
Dependencies Python, NumPy, Pillow, Noto CJK system fonts.
Read GLB bounds and SHA in receipt.json. Audit same-facing axial coplanar projected triangle intersections with audit_final.py. Official Khronos glTF validator report included.
## Integration
Model ID arch-store, same original placement, yaw, collider, action layout. Local source extent within original overall model. No contact-atlas rows bind to arch-store; no contact metadata changes necessary. Existing global lightmaps/probes are still those of the previous geometry; verify appearance before release. New geometry does not add collision changes. The actual old-game standalone render trial reached ready and Start, but target crashed at camera capture under concurrent renderer load; do not claim matched visual pass without new integrated test.
