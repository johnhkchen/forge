# One idea in, one finished 3D object out. `just` lists everything.

set dotenv-load

default:
    @just --list

# Make an object from an idea: brief, picture, mesh, Blender. props: none, held (what a character carries) or all (hats and backpacks too). undress: auto (a real body under clothes that hide it, when the brief says so), none, or the gear to take off ("ruffled skirt, cloak")
make idea props="none" undress="auto":
    baml run make -- --idea "{{idea}}" --props "{{props}}" --undress "{{undress}}"

# Continue a stopped run at its first missing step (props and undress as for make)
resume dir props="none" undress="auto":
    baml run resume -- --dir "{{dir}}" --props "{{props}}" --undress "{{undress}}"

# Only the base body, for a run that has its picture and mesh: draw the character again without the gear named (or what its brief says hides the body), build that, cut the gear out of the clothed mesh. Leaves Blender alone
undress dir gear="auto":
    baml run undress_run -- --dir "{{dir}}" --gear "{{gear}}"

# Pictures of a base body and the clothes cut for it: body, clothes, both, front and quarter, on one sheet (--votes adds garment.py's vote renders)
base-shots body out +garments:
    "{{blender_bin}}" -b --factory-startup -P scripts/base_shots.py -- "{{body}}" "{{out}}" {{garments}} 2>&1 | grep -E '^RESULT|Error|Traceback'

# Only write the briefs for a finished character's props (held, or all); `just resume` each prop's folder to make it
props dir wanted="held":
    baml run props -- --dir "{{dir}}" --wanted "{{wanted}}"

# Only the first step: show the brief Opus would write
brief idea:
    baml run -e 'Describe("{{idea}}")'

# Compile-check and run the offline tests
check:
    baml check
    baml test
    python3 scripts/motion/author_poses.py --check | tail -1
    python3 scripts/motion/test_timeline.py | tail -1
    python3 scripts/motion/test_run_clip.py | tail -1
    python3 scripts/motion/test_screen_motions.py | tail -1
    python3 scripts/sets/test_sets.py | tail -1
    python3 scripts/fight/test_fight.py | tail -1
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/test_marble.py 2>&1 | grep -E '^MARBLE|FAIL'
    python3 scripts/skate/test_skate.py | tail -1
    python3 scripts/world/world.py check | tail -1
    python3 scripts/comic/test_comic.py | tail -1
    python3 scripts/diorama/test_diorama.py | tail -1
    python3 scripts/impostor/test_impostor.py | tail -1
    python3 scripts/test_fabric.py | tail -1
    python3 scripts/casting/test_casting.py | tail -1
    python3 scripts/worker/test_worker.py 2>/dev/null | tail -1
    python3 scripts/casting/test_screen.py | tail -1
    python3 scripts/video/test_video.py 2>/dev/null | tail -1
    python3 scripts/sets/test_camera_path.py | tail -1
    python3 scripts/video/test_omni.py 2>/dev/null | tail -1
    node scripts/rooms/test_rooms.mjs | tail -1
    python3 scripts/rooms/test_rooms_page.py --quick | tail -1

# Would the Blender scripts get past the add-on's safe mode? (every skill script, or the files given)
check-safe *files:
    python3 scripts/check_safe.py {{files}}

# Try the Blender tools on real runs, in a background Blender (a few minutes; leaves the open Blender alone)
test-tools runs="runs":
    python3 scripts/test_tools.py "{{runs}}"

# Open Blender (the MCP add-on starts its server on launch)
blender:
    open -a Blender

# Install the MCP add-on into Blender (one time)
blender-addon:
    uvx --python 3.11 mcp-for-blender install-addon

# Create the TRELLIS.2 serverless endpoint on RunPod (one time)
endpoint:
    scripts/create-endpoint.sh

# Is the TRELLIS.2 endpoint up? (workers, queue)
health:
    curl -sS "https://api.runpod.ai/v2/$TRELLIS_ENDPOINT_ID/health" -H "Authorization: Bearer $RUNPOD_API_KEY"; echo

# Which worker image the live TRELLIS.2 endpoint runs. `just trellis-image set <tag>` changes it (the tag is the commit the image was built from); `just trellis-image rollback` puts back the one before
trellis-image *args:
    scripts/trellis-endpoint-image.sh {{args}}

# A second, temporary TRELLIS.2 endpoint to try a worker image on before the live one gets it: create <tag>, image <id> <tag>, show <id>, delete <id>
trellis-staging *args:
    scripts/trellis-staging.sh {{args}}

# Create the MotionBricks serverless endpoint on RunPod (one time)
motion-endpoint:
    scripts/create-motion-endpoint.sh

# Is the MotionBricks endpoint up? (workers, queue)
motion-health:
    curl -sS "https://api.runpod.ai/v2/$MOTIONBRICKS_ENDPOINT_ID/health" -H "Authorization: Bearer $RUNPOD_API_KEY"; echo

# Which MotionBricks worker answers, and how long it took to boot (starts one if none is up)
motion-info:
    baml run motion_info

# Prove the endpoint end to end: MotionBricks' own generate_once example, run on the worker
motion-selftest:
    baml run motion_selftest

# Fetch the SOMA skeleton from the worker into motion/soma_skeleton.json (one time)
motion-skeleton:
    baml run motion_skeleton

# Is a standing set sound? Marks on the floor and clear of what is in the way, seats the right height, paths clear, every camera holding its marks, the backdrop filling the view (no set named: every set in sets/)
set-check *sets:
    python3 scripts/sets/standing.py check {{sets}}

# Build a set's block-out (set.glb) and its dressing from sets/<set>/set.json and build.json, in a background Blender
set-build set:
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/build_set.py -- "{{set}}" 2>&1 | grep -E '^SETBUILD|Error|Traceback'

# Have Codex paint a set's backdrop from the words in sets/<set>/backdrop.txt (one picture)
set-backdrop set:
    baml run paint_set_backdrop -- --name "{{set}}"

# Use a finished run's object as a set's geometry: copies one of its versions to sets/<set>/set.glb, moved by x y z so the set's origin is where you want it (the ring: 0 -1.36 0.485 puts the middle of the mat at 0). The run is only read
set-from-run set run profile="game" x="0" y="0" z="0":
    python3 scripts/sets/standing.py adopt "{{set}}" "{{run}}/profiles/{{profile}}.glb" {{x}} {{y}} {{z}}
    python3 scripts/sets/standing.py check "{{set}}" | tail -1

# A World Labs Marble world as a set: its collision mesh in metres, floor at 0, squared up around the middle of the room, colored from its splats; writes sets/<set>/set.glb and set.json (a set.json already there keeps its marks, cameras and turn). The world folder is only read
set-from-marble world set splats="500k":
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/from_marble.py -- "{{world}}" "{{set}}" --splats "{{splats}}" 2>&1 | grep -E '^MARBLE|Error|Traceback'
    python3 scripts/sets/standing.py check "{{set}}" | tail -1

# Put a Marble world of a room inside the building made for it (a set with `room` and `marble_seat`, like casting-office): turned, sized and moved to fit, its picture's eye checked against the set's camera. The building itself is kept
marble-seat world set="casting-office" splats="500k":
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/from_marble.py -- "{{world}}" "{{set}}" --splats "{{splats}}" --seat 2>&1 | grep -E '^MARBLE|Error|Traceback'
    python3 scripts/sets/standing.py check "{{set}}" | tail -1

# Write the casting office's set.json and build.json from its numbers, then build it
casting-office:
    python3 scripts/sets/casting_office.py
    just set-build casting-office

# Pictures of a Marble place's page in the gallery at each sharpness, and how fast it draws on this Mac, into evidence/marble/ (the gallery must be running on that port, started with --marble if the world's files are in another checkout)
marble-shots set port="8028" camera="bar":
    python3 scripts/sets/marble_shots.py "{{set}}" --port {{port}} --camera "{{camera}}"

# The same view twice, side by side: a character on a mark as Blender films the set, and as the gallery shows the splats (evidence/marble/<set>-<camera>-side-by-side.png). who is a character's .glb, held at `second` of its clip
marble-compare set who mark="bar" camera="bar" second="0.5" port="8028":
    mkdir -p evidence/marble
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/set_still.py -- "{{set}}" --camera "{{camera}}" --size 1280x720 --out "{{justfile_directory()}}/evidence/marble/{{set}}-{{camera}}-blender.png" --stand "{{who}}" "{{mark}}" --second {{second}} 2>&1 | grep -E '^STILL|Error|Traceback'
    python3 scripts/sets/marble_shots.py "{{set}}" --port {{port}} --one "/{{camera}}?detail=full_res&bare=1" "evidence/marble/{{set}}-{{camera}}-splats.png"
    ffmpeg -y -loglevel error -i "evidence/marble/{{set}}-{{camera}}-blender.png" -i "evidence/marble/{{set}}-{{camera}}-splats.png" -filter_complex hstack "evidence/marble/{{set}}-{{camera}}-side-by-side.png"
    @echo "COMPARE evidence/marble/{{set}}-{{camera}}-side-by-side.png (left: Blender, right: the splats)"

# A Marble room as diorama pictures for TRELLIS: opened like a doll's house, from high up at three quarters, on white; the painted mesh and the splats through the same cameras, into evidence/marble/diorama/ (the gallery must be running on that port, from this checkout)
marble-diorama set world port="8028":
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/marble_diorama.py -- "{{set}}" "{{world}}" 2>&1 | grep -E '^DIORAMA|Error|Traceback'
    python3 scripts/sets/marble_shots.py "{{set}}" --port {{port}} --views evidence/marble/diorama/views.json

# Lay a mesh (TRELLIS's, made from a picture of the place) over a Marble set and say how far apart the surfaces are: median and 90th percentile, by floor, walls, ceiling and things
marble-fit set mesh out="":
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/fit_to_marble.py -- "{{set}}" "{{mesh}}" {{ if out != "" { "--out \"" + out + "\"" } else { "" } }} 2>&1 | grep -E '^FIT|Error|Traceback'

# One picture of an empty set through one of its own cameras, for its card in the gallery (sets/<set>/card.png)
set-card set camera="":
    "{{blender_bin}}" -b --factory-startup -P scripts/sets/set_still.py -- "{{set}}" {{ if camera != "" { "--camera " + camera } else { "" } }} 2>&1 | grep -E '^STILL|Error|Traceback'

# Is the world sound? Every place passes set-check, no two footprints overlap, every toon stands on a mark, and the newest epoch is the world as it is now
world-check:
    python3 scripts/world/world.py check

# Write the reset's places (grass, boxing-house, settlement, spawn) as sets from data, letter their signs, and build each in a background Blender (none named: all four)
world-places *places:
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/world/places.py {{places}}
    python3 scripts/world/signs.py
    for place in $(python3 scripts/world/places.py {{places}} | awk '{print $2}' | tr -d ':'); do
        "{{blender_bin}}" -b --factory-startup -P scripts/sets/build_set.py -- "$place" 2>&1 | grep -E '^SETBUILD|Error|Traceback'
        "{{blender_bin}}" -b --factory-startup -P scripts/sets/set_still.py -- "$place" 2>&1 | grep -E '^STILL|Error|Traceback'
    done

# Bring the light versions of the runs' objects to where the world uses them (the ring, the kettle, the bread, the microphone, the ninja's camera), unpacked so a browser needs no decoder
world-stock runs="runs":
    python3 scripts/world/world.py stock "{{runs}}"

# Stand the world's toons up: each in its pose from world.json, as a small still .glb in world/toons/ (none named: everyone)
world-toons runs="runs" *toons:
    "{{blender_bin}}" -b --factory-startup -P scripts/world/pose_toons.py -- "{{runs}}" {{toons}} 2>&1 | grep -E '^TOON|Error|Traceback'

# Save the world as it is now as an epoch (world/epochs/<name>.json). Old epochs are never edited: when the world changes, save a new one
world-epoch name title="" caption="":
    python3 scripts/world/world.py save-epoch "{{name}}" {{ if title != "" { "--title \"" + title + "\"" } else { "" } }} {{ if caption != "" { "--caption \"" + caption + "\"" } else { "" } }}

# What the gallery's first view of the world fetches (files and MB), and what waits until you come close
world-load:
    python3 scripts/world/world.py load

# Try walking around the world in a headless Chrome at phone size: a scripted walk, what is solid, what places say (add a folder to also take pictures)
world-walk runs="runs" shots="":
    python3 scripts/world/test_walkabout.py "{{runs}}" {{ if shots != "" { "--shots \"" + shots + "\"" } else { "" } }}

# Pictures of the gallery's world view at phone and desktop width, into evidence/world/ (the gallery must be running on that port)
world-shots port="8028" *places:
    python3 scripts/world/shots.py --port {{port}} {{places}}

# BUY HOUSE: Opus designs a house for a toon from their own brief, and it is built as a set in sets/<house name>/ (a new folder each time). Put it in the world by naming it in world.json
buy-house toon runs="runs" wish="":
    baml run buy_house -- --toon "{{toon}}" --runs "{{runs}}" --wish "{{wish}}"

# Build a kept house design again (sets/<house>/design.json), without asking anyone
house-build house runs="runs":
    python3 scripts/world/build_house.py "{{house}}" --runs "{{runs}}" | grep -E '^HOUSE'

# Take the pictures that can hang behind the ninja's stage: one of each place in the world, through that place's own camera (sets/studio/backdrops/)
studio-backdrops:
    python3 scripts/world/world.py backdrops

# Make a shot from its plan in motion/shots/<shot>.json: choreograph, place our poses, generate the motion (in pieces, if a beat is made from a sentence), measure it, film it. A take (a plan with a segment and roles, like studio-guest-entrance) makes every role and films from every camera of its set
shoot shot="hero-rooftop":
    baml run shoot -- --shot "{{shot}}"

# Put a character in a finished shot: its skeleton, limits and planted feet, plus a prop on its sockets (writes into shots/<shot>/). clip names the cut: hero, or hero-mixed for a second cut. For a take, the cast is in its plan: `character` is the folder their runs are in (`just cast studio-guest-entrance runs "" guest-entrance`), and it is filmed from every camera
cast shot character="runs" prop="" clip="hero":
    baml run cast -- --shot "{{shot}}" --character "{{character}}" --prop "{{prop}}" --clip "{{clip}}"

# Copy a shot's clips into the character's own folder, so the gallery shows a Hero button for it (clip as for cast). Never writes over another cut's files
clip-to-gallery shot character clip="hero":
    #!/usr/bin/env bash
    set -euo pipefail
    for version in lowpoly midpoly; do
        for kind in glb json; do
            [ -f "shots/{{shot}}/$version-{{clip}}.$kind" ] && cp "shots/{{shot}}/$version-{{clip}}.$kind" "{{character}}/profiles/$version-{{clip}}.$kind"
        done
    done
    ls "{{character}}/profiles" | grep -- '-{{clip}}\.'

# Stage a fight from its script (scripts/fight/fights/<fight>.json) on two characters' run folders: lay it out on one timeline, bake each fighter, and film it from every camera of its set with hitstop, camera shake and impact flashes (into shots/fight-<fight>/, or out). One background Blender per camera
fight fight left right out="":
    #!/usr/bin/env bash
    set -euo pipefail
    out="{{ if out != "" { out } else { "shots/fight-" + fight } }}"
    mkdir -p "$out"
    "{{blender_bin}}" -b --factory-startup -P scripts/fight/apply_fight.py -- "scripts/fight/fights/{{fight}}.json" "$out" --left "{{left}}" --right "{{right}}" 2>&1 | grep -E '^FIGHT|Error|Traceback'
    rm -f "$out/films.json"
    for camera in $(python3 -c "import json, sys; sys.path.insert(0, 'scripts/sets'); import standing; print(' '.join(standing.load(json.load(open('$out/fight.json'))['set'])['cameras']))"); do
        "{{blender_bin}}" -b --factory-startup -P scripts/fight/film_fight.py -- "$out" --cameras "$camera" 2>&1 | grep -E '^FILM|Error|Traceback' &
    done
    wait

# A character as flat cards, one a bone: cut a rigged version (one with a walk) into rigid parts and picture each from all around, into <run>/profiles/<version>-impostor-<look>-joined/ (the comic look unless told). more: bake_impostor.py's flags (--views 26,62 --px 128; --look pixel or --look joe for the sheet of another look; a pixel sheet of a model that has a face recipe in scripts/impostor/faces/ gets a finer head and a drawn face; --lap, --ball and --smooth-cm for how the joints are cut; --held 0 to let a shoulder's two cards borrow each other's skin as far as the pull goes, as cuts before "Shoulders that hold" did). The gallery then shows it at #/cards/<run>, and a field of them at #/tag/<run>. Half a minute a view set; never touches the open Blender
impostor run version="painted" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" "{{version}}" {{ if more == "" { "--views 26,62,114" } else { more } }} 2>&1 | grep -E '^IMPOSTOR|^RESULT \{"folder|Error|Traceback'

# Cards pictured from a character's detailed mesh (final.glb, some 290,000 triangles; for one whose clothes hide the body, the base body with each hiding garment put back on as a mesh of its own) instead of a rigged version: the detailed mesh is given that version's skeleton (weights taken from the nearest place on its surface, garment from garment and body from body), then pictured as pixel art (96 pixels a metre, the head at 192 with its folds drawn in, into detailed-impostor-pixel-clear/), in the comic look and for bold ink, each part from 42 directions (the 26 and a ring more near each end of its bone: an arm pointed at the eye broke up between two pictures 45 degrees apart; half as much again to hold and to fetch). The cards play the rigged version's clips; the gallery offers it as "Detailed model"
impostor-detailed run from="painted":
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/rig_detailed.py -- "{{run}}" --from "{{from}}" 2>&1 | grep -E '^RIG|^RESULT|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" detailed --look pixel --views 42 --px 96 --soften 512 --plays "{{from}}" --title "Detailed model" 2>&1 | grep -E '^IMPOSTOR views .*sheet|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" detailed --views 42 --soften 512 --plays "{{from}}" --title "Detailed model" 2>&1 | grep -E '^IMPOSTOR views .*sheet|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" detailed --look joe --views 42 --soften 512 --plays "{{from}}" --title "Detailed model" 2>&1 | grep -E '^IMPOSTOR views .*sheet|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_joints.py -- "{{run}}" detailed 2>&1 | grep -E '^JOINTS .*(skinned|necked)|^JOINTS left|^JOINTS the dress|Error|Traceback'

# Cards that go two surfaces deep: every picture of a character's detailed mesh baked again with what lay behind its first surface and can be seen from a little to one side (the crown of a hat behind its brim, a wrist inside a cuff), for the comic look, bold ink and "Pixels, both", then the joint pieces on top. Writes detailed-impostor-<look>-layered/ and -layered-necked/, which the pages read first; the sheets that were there are left alone (`?layers=off` on a page reads those), and "Pixels, baked" keeps its own. Needs `just impostor-detailed` done first (the detailed mesh's skeleton). Five minutes; never touches the open Blender
impostor-layered run from="painted":
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" detailed --layers 2 --look pixel --views 42 --px 96 --soften 512 --plays "{{from}}" --title "Detailed model" 2>&1 | grep -E '^IMPOSTOR views .*sheet|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" detailed --layers 2 --views 42 --soften 512 --plays "{{from}}" --title "Detailed model" 2>&1 | grep -E '^IMPOSTOR views .*sheet|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_impostor.py -- "{{run}}" detailed --layers 2 --look joe --views 42 --soften 512 --plays "{{from}}" --title "Detailed model" 2>&1 | grep -E '^IMPOSTOR views .*sheet|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_joints.py -- "{{run}}" detailed --from joe-layered,pixel-clear-layered,comic-layered 2>&1 | grep -E '^JOINTS .*(skinned|necked)|^JOINTS left|^JOINTS the dress|Error|Traceback'

# Count what the layers behind a card's first surface fill, with no browser: a take's cast drawn from the sheets one surface deep and from the layered ones, through the set's crew camera, from 2 m and from 1 m of each head, against the real model (holes, bare pixels, what sticks out; over the whole figure and round the head, where a hat is). Writes out/layers-<tag>.json. more: any of judge_layers.py's flags (--only right --stills right@18:close ...)
impostor-layers take="crew-candy-shop" tag="after" out="evidence/layers" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_layers.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^LAYERS .*\||^RESULT \{"out|Error|Traceback'

# Give a character's flat cards real joints: for every knee, elbow, hip and shoulder a small piece of the model itself, with its skeleton's pull, drawn where the cards step aside; and one more for the neck, the collar and the tops of both shoulders, so the head and arms do not come away from the chest (the cards must be baked first: `just impostor` or `just impostor-detailed`). Writes <version>-impostor-<look>-necked/ beside each set of cards, which the pages read first; the cards' own sheets, and the older -skinned/ pieces, are left alone. more: bake_joints.py's flags (--triangles 320, --zone knee=1.6,..., --leave forearm_l to leave a joint to its cards, --kinds knee,elbow,hip,shoulder for no neck piece, --even 0.03 and --cloth 0.5 for how the neck piece's pull is worked over, --pull rig for the rig's own; --head-aside 0 to keep the head's card whole up the neck, --armpit off to draw a shoulder's piece from outside only, as before "No flaps"; --side 0 to stop a shoulder's piece at its zone, not as far as the arm drags the skin of the side, as before "An armpit that holds"; --weld off, --neck-pull tidy, --neck-over 0 for the neck piece as it was). Twenty to forty seconds; never touches the open Blender
impostor-joints run version="detailed" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/bake_joints.py -- "{{run}}" "{{version}}" {{more}} 2>&1 | grep -E '^JOINTS|^RESULT \{"folders|Error|Traceback'

# Does a bent joint read as the joint it is? A take's cast drawn as cards, joint by joint, against the real models posed the same: how well the light and dark there follows the model's (likeness), how much is a dark blot the model has not got, how far the colour is off, and pixels left bare; bold ink and "Pixels, both", through the set's crew camera, from 2 m and from 1 m. Writes joints[-tag].json into out. more: judge_joints.py's flags (--sheets joined for the cards without the pieces in their joints; --at 38 --deep 2 for which moments; --stills asked for pictures)
impostor-knees take="crew-candy-shop" tag="after" out="evidence/knees" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_joints.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^JOINTS .*\||^RESULT \{"out|Error|Traceback'

# Does a dress hold together as cards? A take's dancer as cards against the real model posed the same, at the moments that ask most of a skirt (the widest lunge, the widest side-step, the deepest stance, the hem flung furthest on its swing chains), through the take's moving camera, the set's crew camera and from 2 m: how well the skirt's light and dark follows the model's (the polka dots, the tiers), how many of its pixels are left bare, how many of those are torn open inside the figure (the stage seen through the skirt between the legs), and how many stick out. ways sets cards side by side, each a profiles folder and which of its sheets: --ways before=<a run baked with --dress off>:necked,after=:necked (the run's own when the folder is left out). Into out as dress-<tag>.json, with --stills all for a still of every moment from every eye. No browser; never touches the open Blender
impostor-dress take="groove-flamenco" tag="after" out="evidence/dress" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_dress.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^DRESS .*pictures|^RESULT \{"out|Error|Traceback'

# Do her legs stay under her skirt, and her hem off the floor? Every frame of a take's films (the .glb the cast made, as Blender films it and the pages play it, cards and all): how deep the skirt goes into a thigh or a shin past where it rested as made (cm, and on how many frames), on how many frames a leg's middle line goes out through the cloth (not under the hem), how far the cloth is below the floor, and how far the chains swing and the hem shakes, so a fix that stiffens the skirt shows. Any garment whose swing chains hang from the hips or the spine counts. Into out as legs-<tag>.json. more: judge_legs.py's flags (--glb a.glb,b.glb for other films; --shots for another shots folder; --every 2)
impostor-legs take="groove-flamenco" tag="after" out="evidence/unclip" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_legs.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^LEGS|^RESULT \{"out|Error|Traceback'

# Do the head and the arms hold to the chest? A take's cast as cards against the real models posed the same, in a disc that holds the neck, the collar and both shoulders, at the moments of the dance where the head is turned furthest, an arm raised highest, a shoulder shrugged most and the chest twisted most, through the set's camera, from 2 m and from 1 m: likeness, blots, pixels left bare and pixels that stick out, and how far the skin there is drawn from where the model has it, in centimetres. Into out as joints-<tag>.json. more: judge_joints.py's flags (--sheets skinned for the cards as they were before the neck piece; --stills yoke for a still of every moment from every eye: the real model, then the cards in each look). No browser; never touches the open Blender
impostor-neck take="crew-candy-shop" tag="after" out="evidence/neck" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_joints.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" --kinds neck,shoulder,yoke --at "" {{more}} 2>&1 | grep -E '^JOINTS .*\|(yoke|neck|shoulder)\|(all|asked|turn|raise|shrug|twist)|^RESULT \{"out|Error|Traceback'

# Do her shoulders hold through an arm raised overhead? impostor-neck for a take filmed with a moving camera (the groove dance's push-in): the neck, the collar and both shoulders as cards against the real model, at the moments the dance asks most of them (an arm raised highest among them), through the take's own camera, the set's crew camera, from 2 m and from 1 m; layered cards with their pieces, as the pages read them. Into out as joints-<tag>.json. more: judge_joints.py's flags (--runs <a folder of runs> for cards baked elsewhere: a before; --stills yoke; --stills who:raise for what draws each pixel at the raises, and what is bare and what sticks out). No browser; never touches the open Blender
impostor-shoulders take="groove-flamenco" tag="after" out="evidence/shoulders" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_joints.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" --kinds neck,shoulder,yoke --at "" --eyes push,crew,2,1 --sheets layered-necked {{more}} 2>&1 | grep -E '^JOINTS .*\|(yoke|neck|shoulder)\|(all|asked|turn|raise|shrug|twist)|^RESULT \{"out|Error|Traceback'

# Stills of a take's faces on the watch page (pixel cards, and meshes drawn small), from the set's camera and close on each, and how many pixels each face gets, into out as <tag>-*.png and <tag>-faces.json (the gallery must be running on that port; needs Chrome)
face-shots take="crew-candy-shop" tag="after" port="8028" out="evidence/faces" at="12":
    python3 scripts/impostor/face_shots.py --base "http://localhost:{{port}}/" --take "{{take}}" --tag "{{tag}}" --out "{{out}}" --at "{{at}}" | grep -E '^FACES|Error|Traceback'

# Count how much of each face is left when a take's cast is drawn as cards, against the real models posed the same: eyes, brows, mouth, spectacles, a patch, in bold ink and in "Pixels, both", through the set's crew camera, from 2 m and from 1 m. Writes faces[-tag].json into out. more: judge_faces.py's flags (--pixel old for the pixel look as it was before the head had a grid of its own; --why to say where a face is lost; --stills frontman@24:crew,... for pictures)
impostor-faces take="crew-candy-shop" tag="after" out="evidence/clear" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_faces.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^FACES .*\||^RESULT \{"out|Error|Traceback'

# Stills of a take's heads on the watch page in bold ink and in "Pixels, both", through the set's camera, from 2 m and from 1 m, each head cut out and blown up, into out as <tag>-*.png (the gallery must be running on that port; needs Chrome). Then `python3 scripts/impostor/clear_shots.py --sides joe:after,pixel-both:before,pixel-both:after` lays them side by side
clear-shots take="crew-candy-shop" tag="after" port="8028" out="evidence/clear" at="24":
    python3 scripts/impostor/clear_shots.py --base "http://localhost:{{port}}/" --take "{{take}}" --tag "{{tag}}" --out "{{out}}" --at "{{at}}" | grep -E '^SHOTS|Error|Traceback'

# Does a character drawn as cards hold together while it moves? One of its own clips (the warm-up, a screen test) played as cards and as the model the cards were pictured from, the whole figure from the same eye every half second, with no browser: how much of the body the cards leave bare, draw outside it, or draw in the wrong colour (a scrap of the chest carried off by an arm), at a middle frame and at the worst, into out/motion-<tag>.json. more: judge_motion.py's flags (--clips rom,screen-reach-up,screen-kick; --eyes front,quarter; --sheets comic-layered-necked for a character baked with layers; --stills worst for a picture of the worst moment of each; --only upper_arm_r for what one card holds; --views, --no-depth and --around to tell causes apart). A second a frame; never touches the open Blender
impostor-motion run tag="after" out="evidence/motion" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_motion.py -- "{{run}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^MOTION|^RESULT \{"out|Error|Traceback'

# Judge a character's flat cards against the real model, with no browser: the same frames drawn both ways from the same eye, and how far apart they are (outline, colour, gaps at the joints, how often a picture is swapped). Writes judge.json, stills and films into out. clips: name=file.glb pairs; more: any of judge_impostor.py's flags
impostor-judge run version="painted" out="evidence/impostor" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_impostor.py -- "{{run}}/profiles/{{version}}-impostor-comic-joined" --out "{{out}}" --clip "walk={{run}}/profiles/{{version}}-walk.glb" {{more}} 2>&1 | grep -E '^JUDGE|^RESULT|Error|Traceback'

# Count what shows at the joints of a take's cast drawn as cards, against the real models posed the same and drawn the same way: dark lines that are not there, and see-through gaps, in every look, from the set's crew camera and from 2 m, in the dance and in a walk. Writes seams[-tag].json into out. more: judge_seams.py's flags (--sheets old for the sheets as they were before the joints were mended; --why to say what the gaps come from; --stills left@24:close,... for pictures)
impostor-seams take="crew-candy-shop" tag="after" out="evidence/seams" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/impostor/judge_seams.py -- --take "{{take}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^SEAMS [a-z]+\||^BENT|^WHY|^RESULT \{"out|Error|Traceback'

# Stills of a take's bent joints from two galleries side by side (say, main's and a branch's): a square round each joint through the set's camera, from 2 m and from 1 m, into out as <joint>-<look>.png (both galleries must be running; needs Chrome). A gallery is its port and a slash; "8045/?joints=cards" is that gallery with the pieces of the real model left out of the joints, so one gallery can be its own before. more: joint_shots.py's flags (--joints knee=1:shin_l@16.25,... --looks joe,pixel-both --stage 42.25)
joint-shots before="8030/" after="8028/" take="crew-candy-shop" out="evidence/joints" *more:
    python3 scripts/impostor/joint_shots.py "before=http://localhost:{{before}}" "after=http://localhost:{{after}}" --take "{{take}}" --out "{{out}}" {{more}} | grep -E '^SHOTS|Error|Traceback'

# Stills of a take's joints on the watch page: the stage from the set's camera, close on each of the cast, and closer still on an elbow and a knee, as cards in every look, and the stage as meshes, into out as <tag>-*.png (the gallery must be running on that port; needs Chrome)
seam-shots take="crew-candy-shop" tag="after" port="8028" out="evidence/seams" at="24":
    python3 scripts/impostor/seam_shots.py --base "http://localhost:{{port}}/" --take "{{take}}" --tag "{{tag}}" --out "{{out}}" --at "{{at}}" | grep -E '^SHOTS|Error|Traceback'

# The flat cards' own tests: the arithmetic, a ball drawn from between its pictures, the page's arithmetic against Python's (in node), and a baked character if runs has one
impostor-test runs="runs":
    python3 scripts/impostor/test_impostor.py "{{runs}}"

# Put a character on the skateboard and have it ride a run on the halfpipe, from its script (scripts/skate/rides/<ride>.json): lay the run out, bake the rider on his board, carry both along the ramp, and film it from every camera of the set (into shots/halfpipe-<ride>/, or out). versions: lowpoly, or lowpoly,midpoly. One background Blender per camera
skate ride character versions="" out="":
    #!/usr/bin/env bash
    set -euo pipefail
    out="{{ if out != "" { out } else { "shots/halfpipe-" + ride } }}"
    mkdir -p "$out"
    "{{blender_bin}}" -b --factory-startup -P scripts/skate/apply_ride.py -- "scripts/skate/rides/{{ride}}.json" "$out" --character "{{character}}" {{ if versions != "" { "--versions " + versions } else { "" } }} 2>&1 | grep -E '^RIDE|Error|Traceback'
    rm -f "$out/films.json" "$out/cast-ride.json"
    for camera in $(python3 -c "import json, sys; sys.path.insert(0, 'scripts/sets'); import standing; print(' '.join(standing.load(json.load(open('$out/ride.json'))['set'])['cameras']))"); do
        "{{blender_bin}}" -b --factory-startup -P scripts/skate/film_ride.py -- "$out" --cameras "$camera" 2>&1 | grep -E '^FILM|Error|Traceback' &
    done
    wait

# Only lay a run out, with no Blender: what each pass turns out to be and what is measured (body: a rider.body.json, or the fight kit's test bodies)
skate-plan ride body="scripts/fight/test_bodies.json" out="shots/halfpipe-plan":
    python3 scripts/skate/ride.py "scripts/skate/rides/{{ride}}.json" "{{body}}" "{{out}}"

# Write the halfpipe's set.json from its numbers (scripts/skate/halfpipe_set.py) and build its geometry from the same numbers, in a background Blender
halfpipe-build:
    python3 scripts/skate/halfpipe_set.py
    "{{blender_bin}}" -b --factory-startup -P scripts/skate/build_halfpipe.py -- halfpipe 2>&1 | grep -E '^HALFPIPE|Error|Traceback'

# Build the skateboard (world/props/skateboard.glb and its card) from scripts/skate/board.py, in a background Blender
skate-board:
    "{{blender_bin}}" -b --factory-startup -P scripts/skate/build_board.py 2>&1 | grep -E '^BOARD|Error|Traceback'

# The halfpipe's and the riding kit's own tests, without Blender: the ramp's cut, wheels on the surface, energy, feet on the bolts, joint limits, grabs, a pose from a clip
skate-test:
    python3 scripts/skate/test_skate.py

# The fight kit's own tests, without Blender: frame data, reactions on the active frame, hitstop, reach, the mat, joint limits, footwork
fight-test:
    python3 scripts/fight/test_fight.py

# Bring a video of yours (a dance, anything with a person moving): copies it to videos/<name>/source.mp4. start and end, in seconds, keep only that stretch. Nothing is downloaded; videos/ stays out of git
video-add file name="" start="" end="":
    python3 scripts/video/clip.py add "{{file}}" "{{name}}" --start "{{start}}" --end "{{end}}"

# Turn a clip into motion for our characters: does whatever comes next (the cuts, the people in each shot, then your choice in the gallery at #/video/<name>, the motion, the shot, a film beside the clip). Run it again to carry on. again=<step> redoes from ready, cuts, people, choice, motion, shot or film; also=1:2 makes person 2 of shot 1 too, for a shot list that asks for them. Finding people and making motion use your GEM-X endpoint on RunPod
video name again="" also="":
    python3 scripts/video/video.py "{{name}}" {{ if again != "" { "--again " + again } else { "" } }} {{ if also != "" { "--also " + also } else { "" } }}

# Where several dancers of one clip stand relative to each other over some seconds (people: their numbers, with commas), read from the picture: where each starts and ends on a stage whose middle is origin (x,z), and the closest any two come
video-formation clip people from to origin="0,0" spread="1.0" travel="1.0":
    python3 scripts/video/formation.py "{{clip}}" --people "{{people}}" --from {{from}} --to {{to}} --origin="{{origin}}" --spread {{spread}} --travel {{travel}}

# Play a shot or a take through with stand-ins for Kimodo and MotionBricks (no RunPod): its video beats are the real thing, everything is where and when it will be, and it says how close people come. Into a folder of your choosing, never shots/
rehearse shot folder:
    python3 scripts/video/rehearse.py "motion/shots/{{shot}}.json" "{{folder}}"

# Film a character you cast in a clip's shot (`just cast video-<name> runs/<character>`) beside the clip, in step: videos/<name>/side-by-side-lowpoly-<clip>.mp4
video-film name clip="hero":
    python3 scripts/video/film.py "videos/{{name}}" "shots/video-{{name}}" --cast "lowpoly-{{clip}}"

# The best 10 to 15 seconds of a clip's shot for a short film: lively, arms up, a turn, still at both ends, clear of any seam (shot: video-<name>)
video-stretch shot shortest="10" longest="15":
    python3 scripts/video/pick_stretch.py "shots/{{shot}}" --shortest {{shortest}} --longest {{longest}}

# What a shot's moving camera sees of the figure, second by second (motion/shots/<shot>.json's moving_cameras)
camera-path shot camera="":
    python3 scripts/sets/camera_path.py "shots/{{shot}}" {{camera}}

# Draw every picture a restyle needs (motion/restyles/<name>.json): bold ink, its background and the dancer's mask from the gallery's own page (the gallery must be running on port), the shaded film, its background and depth from a background Blender, the character from the side and back. Free
omni-film name port="8052":
    python3 scripts/video/omni.py film "{{name}}" --port {{port}}

# Pack a restyle into exports/omni/<name>/ (out of git): source.mp4 (bold ink) and the other passes, first and last pictures, reference pictures, the three prompts, manifest.json
omni-pack name:
    python3 scripts/video/omni.py pack "{{name}}"

# Send a packed segment to Gemini Omni Flash: route edit (our film + 2 pictures, the default), frames (first and last pictures, 10 s) or generate (6 pictures). Without go it prints exactly what it would send and what it would cost, and stops. Needs GEMINI_API_KEY in .env
omni-send export route="edit" go="":
    python3 scripts/video/omni.py send "{{export}}" "{{route}}" {{go}}

# Did a restyle keep our dance? GEM-X reads the dancer's motion off what came back (RunPod: costs) and it is compared with ours, joint by joint and in time. Without go it says what it would do and cost
omni-drift export result go="":
    python3 scripts/video/omni.py drift "{{export}}" "{{result}}" {{go}}

# Try everything around the video model with no GPU: a drawn clip, a stand-in for GEM-X, then the film and a character from RUNS in a background Blender (a few minutes)
video-test runs="runs":
    python3 scripts/video/test_video.py --cast "{{runs}}"

# Create the GEM-X serverless endpoint on RunPod, for `just video` (one time)
gemx-endpoint:
    scripts/create-gemx-endpoint.sh

# Is the GEM-X endpoint up? (workers, queue)
gemx-health:
    curl -sS "https://api.runpod.ai/v2/$GEMX_ENDPOINT_ID/health" -H "Authorization: Bearer $RUNPOD_API_KEY"; echo

# What Kimodo (text to motion) has fetched onto the volume and loaded, with revisions and timings; the first call on a fresh volume is the one that fetches
text-info:
    baml run text_info

# Point the motion endpoint at another image tag (after the worker image is rebuilt)
motion-image tag:
    #!/usr/bin/env bash
    set -euo pipefail
    image="${MOTIONBRICKS_IMAGE%:*}:{{tag}}"
    curl -sS -X PATCH "https://api.runpod.io/v2/serverless/$MOTIONBRICKS_ENDPOINT_ID" \
      -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
      -d "{\"image\": \"$image\"}" | python3 -c "import sys, json; d = json.load(sys.stdin); print(d.get('id'), d.get('image'), 'version', d.get('version'))"

# Build the pose library (motion/poses.json) from scripts/motion/author_poses.py, checking every pose as a body
poses:
    python3 scripts/motion/author_poses.py

blender_bin := env_var_or_default("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")

# Make tidy-mesh profiles of a finished run, in a background Blender (hero quads web game mobile midpoly lowpoly; walk adds a skeleton and a walk to the last two; run adds a run, once `just runs` has made its clip; painted makes the mid-poly one again on the wardrobe's shared body with the skin-tight gear its wardrobe.json names painted on)
tidy run +profiles:
    #!/usr/bin/env bash
    set -euo pipefail
    src="{{run}}/scene.blend"; [ -f "$src" ] || src="{{run}}/mesh.glb"
    "{{blender_bin}}" -b --factory-startup -P scripts/tidy_profile.py -- "$src" "{{run}}/profiles" {{profiles}} 2>&1 | grep -E '^PROFILE|Error|Traceback'

# Only ask Opus how a run's character walks (weight, stealth, swagger, stiffness); saves nothing
gait run:
    baml run how_it_walks -- --dir "{{run}}"

# A looping run for every character in a folder of runs (each one with a gait.json): one sentence each to Kimodo on the motion worker, cut into a loop, played on the low-poly and mid-poly versions. Says "run skipped: Kimodo not available" and stops cleanly if Kimodo can't be reached
runs dir="runs":
    baml run runs -- --dir "{{dir}}"

# Only show what each character would be asked to run like: its sentence and speed (sends nothing; writes run/ask.json and the request)
run-asks dir="runs":
    python3 scripts/motion/run_clip.py "{{dir}}"/*/ | grep -E '^RUN'

# PAID (a few cents of Kimodo on RunPod): the screen-test motions in motion/library/library.json, each made five times from its one sentence, every take scored, the best kept in motion/library/<id>/. Prints every job and what it would cost and sends nothing unless go is "go". only: motion ids joined by commas (default: all)
screen-motions go="" only="":
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/motion/screen_motions.py plan {{ if only != "" { "--only " + only } else { "" } }} | sed '/^RESULT/d'
    [ "{{go}}" = "go" ] || { echo "Dry run: nothing was sent."; exit 0; }
    baml run screen_motions {{ if only != "" { "-- --only " + only } else { "" } }}
    python3 scripts/motion/screen_motions.py status

# Free: the screen-test motions played on a character's low-poly and mid-poly versions in one background Blender (runs/<run>/profiles/<version>-screen-<id>.glb; its cards play them too), then a line-up of everyone who has played each, for the watch page (#/watch/screen-<id>). run: a run folder, or a word of its name ("lincoln"); motions: ids (default: every one made)
screen-play run *motions:
    python3 scripts/motion/screen_play.py "{{run}}" {{motions}}

# Free: the screen-test motions made by the offline tests' stand-in for Kimodo, into a folder of your own (never motion/library), to try screen-play before paying (python3 scripts/motion/screen_play.py <run> --library <folder>)
screen-rehearse folder only="":
    python3 scripts/motion/screen_motions.py rehearse "{{folder}}" {{ if only != "" { "--only " + only } else { "" } }}

# Picture a walking .glb as a strip of poses (view: side, front or quarter)
walk-strip file out view="side":
    "{{blender_bin}}" -b --factory-startup -P scripts/walk_strip.py -- "{{file}}" "{{out}}" --view {{view}} 2>&1 | grep -E '^STRIP|Error|Traceback'

# Measure a dressed character's .glb (standing or walking): skin through its clothes over the clip, how far they sit off the body, cloth bones
cloth-check +files:
    "{{blender_bin}}" -b --factory-startup -P scripts/cloth_check.py -- {{files}} 2>&1 | grep -E '^CLOTH|Error|Traceback'

# Does loose cloth keep out of the body, off the floor, and still? Any clips of any characters (.glb files, with commas), every frame: how deep each garment goes into the legs, arms, trunk and head past how it was made (cloth pinched between two parts counted apart), a leg out through it, thighs left bare, an arm in through it, the hem under the floor, how far it swings and how much it shakes. Writes out/fabric-<tag>.json; more: --stills 2 for pictures of each clip's worst frames, --stills-at 30,90 of the frames named
fabric-judge glbs tag="after" out="evidence/fabric" *more:
    "{{blender_bin}}" -b --factory-startup -P scripts/fabric_judge.py -- --glb "{{glbs}}" --tag "{{tag}}" --out "{{out}}" {{more}} 2>&1 | grep -E '^FABRIC|^RESULT|Error|Traceback'

# Who wears what loose (each garment's kind, where it hangs from, its chains), and which clips still play cloth moved by an older fabric step, with how to bake each again. No Blender. more: --stale for only what should be baked again, --out file.json
fabric-survey *more:
    python3 scripts/fabric_survey.py {{more}}

# The fabric path's own tests, without Blender: garment kinds, the simulated cloth carried onto bones and kept out of the body, the cards reading the same description, stale clips; and what is baked in runs/
fabric-test runs="runs":
    python3 scripts/test_fabric.py --runs "{{runs}}"

# Measure a painted character's walking .glb (profiles/painted-walk.glb): how far the collar opens on the neck over the clip, the feet against the floor, the body's weights. Or how clean a painted garment's edge is: `just paint-check --edges <template.glb> <garment.png>`
paint-check +files:
    "{{blender_bin}}" -b --factory-startup -P scripts/paint_check.py -- {{files}} 2>&1 | grep -E '^PAINT|^EDGE|Error|Traceback'

# Measure a walking or running character's .glb: where each joint sits in the body around it, how much volume each part keeps over the clip, how much each part shakes
rig-check +files:
    "{{blender_bin}}" -b --factory-startup -P scripts/rig_check.py -- {{files}} 2>&1 | grep -E '^RIG|Error|Traceback'

# Measure a low-poly or mid-poly character's colors against the run's detailed mesh, piece by piece (add --sheet out.png for a picture)
bake-check run +files:
    "{{blender_bin}}" -b --factory-startup -P scripts/bake_check.py -- "{{run}}/scene.blend" {{files}} 2>&1 | grep -E '^BAKE|^SHEET|Error|Traceback'

# Only draw a character's head again, large, from three sides (heads/sheet.png); the next `just tidy` paints the face from it
head-sheet run:
    baml run head_sheet_for -- --dir "{{run}}"

# Picture a character's face in every version of a run, next to its picture: front, three-quarter, side (writes out.png and out.json)
face-sheet run out:
    "{{blender_bin}}" -b --factory-startup -P scripts/face_sheet.py -- "{{run}}" "{{out}}" 2>&1 | grep -E '^FACES|Error|Traceback'

# Measure the faces on a face sheet against the picture: where eyes, nose, mouth and chin sit, how lopsided, how sharp (uv fetches MediaPipe the first time)
face-check +sheets:
    uv run --no-project --python 3.11 --with mediapipe==0.10.14 --with opencv-python-headless --with "numpy<2" python scripts/face_check.py {{sheets}} 2>/dev/null

# For a run from before recipes were kept: rebuild its block-out from the transcript in a background Blender and save the recipe, so `just tidy <run> midpoly` works
recipe run:
    #!/usr/bin/env bash
    set -euo pipefail
    "{{blender_bin}}" -b --factory-startup -P scripts/replay_blockout.py -- "{{run}}" 2>&1 | grep -E '^REPLAY|^replay:'
    cp "{{run}}/replay/lowpoly_build.json" "{{run}}/lowpoly_build.json"

# Give a finished character an anatomical body without asking Claude: landmarks, a body built from them, the run's own head and gear kept. Writes lowpoly.glb and lowpoly_build.json into OUT (never the run's own), e.g. `just auto-body runs/<run> /tmp/new` then copy the two files into a copy of the run and `just tidy` it
auto-body run out *flags:
    "{{blender_bin}}" -b --factory-startup -P scripts/auto_body.py -- "{{run}}" "{{out}}" {{flags}} 2>&1 | grep -E '^AUTOBODY|Error|Traceback'

# Measure low-poly and mid-poly bodies against a run's detailed mesh: landmarks, proportions, outlines, cross-sections (out.png and out.json). Each file is label=path, e.g. low=runs/<run>/profiles/lowpoly.glb
anatomy-check run out +files:
    "{{blender_bin}}" -b --factory-startup -P scripts/anatomy_check.py -- "{{run}}" "{{out}}" {{files}} 2>&1 | grep -E '^ANATOMY|Error|Traceback'

# Install AutoRemesher (MIT, adaptive quad remesher) into tools/ for the profiles (macOS)
autoremesher:
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p tools/autoremesher-dl && cd tools/autoremesher-dl
    gh release download 1.2.0 -R huxingyi/autoremesher -p 'autoremesher-1.2.0.dmg' --clobber
    echo "4d3295fa2f87567e6b97a732afff511d82ec73a49825476038ce0997c641e9a7  autoremesher-1.2.0.dmg" | shasum -a 256 -c
    mnt=$(mktemp -d); hdiutil attach -nobrowse -readonly -mountpoint "$mnt" autoremesher-1.2.0.dmg >/dev/null
    rm -rf autoremesher.app; cp -R "$mnt/autoremesher.app" .; hdiutil detach "$mnt" >/dev/null
    ./autoremesher.app/Contents/MacOS/autoremesher --version

# Make a comic from a premise: Opus writes it as panels of data, one background Blender draws every panel in the comic style, code letters it and lays out the page (comics/<name>/page.html and a .png). layout: strip (4 panels) or scroll (6 to 10, for a phone). cast and place narrow what Opus may use ("lincoln, roosevelt", "ring"); canon=no marks a side story, outside the main one
comic premise layout="strip" cast="" place="" name="" runs="runs" canon="yes":
    baml run comic -- --premise "{{premise}}" --layout "{{layout}}" --cast "{{cast}}" --place "{{place}}" --name "{{name}}" --runs "{{runs}}" --canon "{{canon}}"

# Draw and letter a comic again from its comics/<name>/comic.json, after editing it by hand (asks no model anything)
comic-again name runs="runs":
    baml run draw_comic -- --name "{{name}}" --runs "{{runs}}"

# Only letter and lay out a drawn comic again (after changing the lettering or the page, not the pictures)
comic-page name:
    python3 scripts/comic/layout.py "comics/{{name}}"

# What a comic can be made from right now: the cast, each one's poses, clip moments and expressions, the places
comic-kit runs="runs":
    python3 scripts/comic/kit.py --runs "{{runs}}"

# Give a cast member (comics/cast.json) its expressions: draw its head in the comic style, have Codex draw the sheet of eight faces from it (one Codex image), cut the sheet and fit each face to the head. comics/cast/<who>/faces.png shows the fit
expressions who runs="runs":
    #!/usr/bin/env bash
    set -euo pipefail
    fit() { "{{blender_bin}}" -b --factory-startup -P scripts/comic/face_fit.py -- "$1" "{{who}}" --runs "{{runs}}" 2>&1 | grep -E '^FACE|Error|Traceback' | cut -c1-240; }
    fit head
    baml run expression_sheet -- --who "{{who}}" --runs "{{runs}}"
    fit cut
    fit show

# Only cut and fit a cast member's expression sheet again (after changing its face region in comics/cast.json); no Codex
expressions-fit who runs="runs":
    #!/usr/bin/env bash
    set -euo pipefail
    for step in cut show; do "{{blender_bin}}" -b --factory-startup -P scripts/comic/face_fit.py -- "$step" "{{who}}" --runs "{{runs}}" 2>&1 | grep -E '^FACE|Error|Traceback' | cut -c1-240; done

# Before and after: each rigged character file as a plain render and in the comic style, side by side (out/<name>.png)
comic-style out +files:
    "{{blender_bin}}" -b --factory-startup -P scripts/comic/style_stills.py -- "{{out}}" {{files}} 2>&1 | grep -E '^STILLS|Error|Traceback'

# Picture every comic pose (motion/comic_poses.json) on one rigged character, to check a new pose
comic-poses file out:
    "{{blender_bin}}" -b --factory-startup -P scripts/comic/pose_sheet.py -- "{{file}}" "{{out}}" 2>&1 | grep -E '^POSES|Error|Traceback'

# Build a diorama from its plan (dioramas/<name>/diorama.json) in a background Blender: the toons posed and placed on a wooden base, as one light diorama.glb, with its pictures and its card
diorama name runs="runs":
    "{{blender_bin}}" -b --factory-startup -P scripts/diorama/build_diorama.py -- "{{name}}" --runs "{{runs}}" 2>&1 | grep -E '^DIORAMA|Error|Traceback'

# Is a diorama's plan sound? Marks, poses, props and cameras that exist, nobody planned inside anybody (none named: every diorama)
diorama-check *names:
    python3 scripts/diorama/diorama.py check {{names}}

# Try a pose or a camera: quick small pictures of a diorama into dioramas/<name>/draft/, and what the build would measure. Writes nothing else (cameras: one or more, with commas; none: the first)
diorama-draft name cameras="" runs="runs":
    "{{blender_bin}}" -b --factory-startup -P scripts/diorama/build_diorama.py -- "{{name}}" --runs "{{runs}}" --draft {{cameras}} 2>&1 | grep -E '^DIORAMA|Error|Traceback'

# What the gallery's front page fetches for a diorama (files and MB), and what waits for a tap
diorama-load name:
    python3 scripts/diorama/diorama.py load "{{name}}"

# Pictures of the gallery's front page at phone and desktop width, and every byte it fetched, into evidence/diorama/ (the gallery must be running on that port)
diorama-shots port="8028":
    python3 scripts/diorama/shots.py --port {{port}}

# Casting (scripts/casting, casting/<role>/): how far each part has come, and everyone trying out for it
casting role="":
    python3 scripts/casting/casting.py status {{role}}

# What a casting step would do and cost, without doing it (step: headshots, screen, mesh, take, tape, judge, revise)
casting-plan step role candidate="":
    python3 scripts/casting/casting.py plan "{{step}}" "{{role}}" {{candidate}} | sed '/^RESULT/d'

# PAID (Codex pictures; Opus too with more): `variations` headshots of every look in casting/<role>/role.json (each a different design of the same brief), drawing only what is missing, and first `more` new looks written by Opus. Then the free screen test. Prints the cost and stops unless go is "go"
casting-headshots role go="" more="0" variations="1":
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/casting/casting.py plan headshots "{{role}}" --more {{more}} --variations {{variations}} | sed '/^RESULT/d'
    [ "{{go}}" = "go" ] || { echo "Dry run: nothing was started. To spend it: just casting-headshots {{role}} go {{more}} {{variations}}"; exit 0; }
    baml run casting_headshots -- --role "{{role}}" --more {{more}} --variations {{variations}}
    just casting-screen "{{role}}"
    python3 scripts/casting/casting.py status "{{role}}"

# Free: the screen test. Every headshot of a part measured on what its breakdown asks for and ranked, into casting/<role>/screen.json and screen-contact-sheet.png (a few seconds). look=look first shows Haiku every headshot once for the must-nots a picture can't be measured for (about $0.21, the CLI prints its own cost)
casting-screen role look="" runs="runs":
    #!/usr/bin/env bash
    set -euo pipefail
    if [ "{{look}}" = "look" ]; then
        uv run --no-project --python 3.12 --with pillow --with numpy --with scipy python scripts/casting/screen.py "{{role}}" --runs "{{runs}}" | grep -E '^RESULT' >/dev/null
        baml run casting_vision -- --role "{{role}}" 2>&1 | grep -E 'cost_usd|vision:|rror' || true
    fi
    uv run --no-project --python 3.12 --with pillow --with numpy --with scipy python scripts/casting/screen.py "{{role}}" --runs "{{runs}}"

# PAID (Codex pictures, on your ChatGPT plan): every colourway written under a look in casting/<role>/role.json drawn from its headshot, only its colours changed; then the free screen test. Prints the plan and stops unless go is "go"
casting-colourways role go="":
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/casting/casting.py plan colourways "{{role}}" | sed '/^RESULT/d'
    [ "{{go}}" = "go" ] || { echo "Dry run: nothing was started. To spend it: just casting-colourways {{role}} go"; exit 0; }
    baml run casting_colourways -- --role "{{role}}"
    just casting-screen "{{role}}"

# Headshots as git keeps them: Codex's full-size PNGs into casting/<role>/headshots/full/ (out of git), a 1024-pixel JPEG of each beside them. The paid steps do this themselves
casting-keep role:
    uv run --no-project --python 3.12 --with pillow --with numpy --with scipy python scripts/casting/screen.py keep "{{role}}"

# PAID (RunPod GPU, a few cents a mesh): the screen test's best few headshots (shots: "brewer,clerk.2", or a number for the best that many) each built by TRELLIS.2 alone, no Claude, no rig, no motion; then, free, stood up, sized and pictured from all round. Prints the cost and stops unless go is "go"
casting-mesh-screen role shots="5" go="":
    #!/usr/bin/env bash
    set -euo pipefail
    picked="{{shots}}"
    case "$picked" in *[!0-9]*) ;; *) picked=$(python3 scripts/casting/casting.py top "{{role}}" "$picked");; esac
    python3 scripts/casting/casting.py plan mesh "{{role}}" --shots "$picked" | sed '/^RESULT/d'
    [ "{{go}}" = "go" ] || { echo "Dry run: nothing was started. To spend it: just casting-mesh-screen {{role}} $picked go"; exit 0; }
    todo=$(python3 scripts/casting/casting.py unbuilt "{{role}}" "$picked")
    [ -z "$todo" ] || baml run casting_mesh_screen -- --role "{{role}}" --shots "$todo"
    python3 scripts/casting/casting.py screen-3d "{{role}}" | sed '/^RESULT/d'

# PAID (a few dollars: TRELLIS.2, Claude in Blender, Kimodo): a shortlisted headshot built into a character, then its reel taped and its camera test run (both free). Prints the cost and stops unless go is "go"
casting-take role candidate go="":
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/casting/casting.py plan take "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
    [ "{{go}}" = "go" ] || { echo "Dry run: nothing was started. To spend it: just casting-take {{role}} {{candidate}} go"; exit 0; }
    baml run casting_take -- --role "{{role}}" --candidate "{{candidate}}"
    python3 scripts/casting/casting.py tape "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
    python3 scripts/casting/casting.py judge "{{role}}" "{{candidate}}" | sed '/^RESULT/d'

# Free: a take's reel and chemistry read, in background Blender: the sides and the warm-up on its skeleton, its cards, the tag moves, the crew's dance in one dancer's place, a sparring bout (into shots/casting/<role>/<candidate>-<n>/). Skips what is there
casting-tape role candidate:
    python3 scripts/casting/casting.py tape "{{role}}" "{{candidate}}" | sed '/^RESULT/d'

# Free: the camera test, the renderer's judges on a take in the crew's dance, summed up into casting/<role>/candidates/<candidate>/scores-<n>.json (about five minutes). again=yes runs judges already run
casting-judge role candidate again="":
    python3 scripts/casting/casting.py judge "{{role}}" "{{candidate}}" {{ if again != "" { "--again" } else { "" } }} | sed '/^RESULT/d'

# Free: the same judges on the cast member a candidate stands in for (the crew's own take), so a score has something to beat
casting-baseline role:
    python3 scripts/casting/casting.py baseline "{{role}}" | sed '/^RESULT/d'

# A callback: the open notes become new takes. Notes on moves or cards are answered first, free (the same build, taped and judged again); notes on the look are PAID (Opus rewrites the brief, Codex redraws it from the last picture, it is built again) and wait unless go is "go"
casting-revise role candidate go="":
    #!/usr/bin/env bash
    set -euo pipefail
    python3 scripts/casting/casting.py plan revise "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
    if python3 scripts/casting/casting.py has-free-notes "{{role}}" "{{candidate}}"; then
        python3 scripts/casting/casting.py retake "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
        python3 scripts/casting/casting.py tape "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
        python3 scripts/casting/casting.py judge "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
    fi
    if python3 scripts/casting/casting.py has-look-notes "{{role}}" "{{candidate}}"; then
        if python3 scripts/casting/casting.py is-stand-in "{{role}}" "{{candidate}}"; then echo "A stand-in is not rebuilt: its notes on the look stay open."; exit 0; fi
        [ "{{go}}" = "go" ] || { echo "Notes on the look wait: nothing paid was started. To spend it: just casting-revise {{role}} {{candidate}} go"; exit 0; }
        baml run casting_revise -- --role "{{role}}" --candidate "{{candidate}}"
        python3 scripts/casting/casting.py tape "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
        python3 scripts/casting/casting.py judge "{{role}}" "{{candidate}}" | sed '/^RESULT/d'
    fi

# Pictures of the casting pages, every stage, at phone and desktop width, into evidence/casting/ (the gallery must be running on that port; needs Chrome)
casting-shots port="8028" candidate="villager":
    python3 scripts/casting/shots.py --port {{port}} --candidate "{{candidate}}"

# Casting's own tests: the files, the board, the costs, the notes, the gallery's casting API, and the screen test on robots drawn in the test (no Blender, no models)
casting-test:
    python3 scripts/casting/test_casting.py
    python3 scripts/casting/test_screen.py

# Vendor the b28 clay style kit into the gallery
sync-kit:
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p gallery/vendor
    curl -fsSL https://b28.dev/kit/b28-clay.css -o gallery/vendor/b28-clay.css
    grep -q -- '--clay-' gallery/vendor/b28-clay.css || { echo "sync-kit: not the b28 clay kit" >&2; exit 1; }
    echo "vendored gallery/vendor/b28-clay.css"

# Serve the gallery to this Mac and phones on the same Wi-Fi
gallery port="8028" runs="runs" shots="shots" videos="videos":
    python3 scripts/gallery.py --port {{port}} --runs "{{runs}}" --shots "{{shots}}" --videos "{{videos}}"

# Only brief, picture and mesh (leaves Blender alone); finish with `just resume`
mesh idea undress="auto":
    baml run make_mesh -- --idea "{{idea}}" --undress "{{undress}}"

# Show the Blender code Claude ran in a run's step (polish, parts, lowpoly)
transcript run step:
    python3 scripts/transcript.py "{{run}}" "{{step}}"

blender_startup := env_var("HOME") + "/Library/Application Support/Blender/5.2/scripts/startup"

# Install the Forge tools into Blender (restart Blender afterwards)
forge-addon:
    #!/usr/bin/env bash
    set -euo pipefail
    dir="{{blender_startup}}"
    mkdir -p "$dir/forge_tools"
    cp blender/forge_tools.py "$dir/forge_tools.py"
    rm -f "$dir/forge_tools/"*.py
    cp .claude/skills/tidy-mesh/scripts/*.py "$dir/forge_tools/"
    echo "Installed $(ls "$dir/forge_tools" | wc -l | tr -d ' ') tools into $dir. Restart Blender to load them."

# Remove the Forge tools from Blender
forge-addon-remove:
    rm -rf "{{blender_startup}}/forge_tools.py" "{{blender_startup}}/forge_tools"

# The cottage (a level of the dollhouse game, #/cottage/santa). Free: check the level file, then open the page in a headless phone.
cottage-check port="8065":
    node scripts/cottage/test_level.mjs
    node scripts/cottage/test_level.mjs showroom
    node scripts/cottage/test_level.mjs campground
    node scripts/cottage/test_level.mjs landscape-kit
    node scripts/cottage/test_level.mjs pottery
    node scripts/cottage/test_level.mjs carpentry
    node scripts/cottage/test_level.mjs street
    node scripts/catalogue/test_catalogue.mjs
    python3 scripts/cottage/test_cottage.py --port {{port}} --gpu
    python3 scripts/cottage/sweep.py --port {{port}} --check
    python3 scripts/cottage/sweep.py --port {{port}} --level showroom --check
    python3 scripts/cottage/sweep.py --port {{port}} --level campground --check
    python3 scripts/cottage/sweep.py --port {{port}} --level landscape-kit --check
    python3 scripts/cottage/sweep.py --port {{port}} --level pottery --check
    python3 scripts/cottage/sweep.py --port {{port}} --level carpentry --check
    python3 scripts/cottage/sweep.py --port {{port}} --level street --check
    python3 scripts/cottage/test_viewer.py --port {{port}} --gpu
    python3 scripts/cottage/test_display.py --port {{port}} --gpu

# Free: the cottage viewer's handheld and camera (gallery/cottage-controls.js) with real touches at four phone sizes and a desktop, and the display pass (gallery/cottage-display.js: off, CRT, LCD); pictures into evidence/viewer/ and evidence/viewer/display/ (the gallery must be running on that port)
viewer-check port="8073":
    python3 scripts/cottage/test_viewer.py --port {{port}} --gpu --shots evidence/viewer
    python3 scripts/cottage/test_display.py --port {{port}} --gpu --shots evidence/viewer/display

# Free: the pottery gallery (pottery/GALLERY.md): the exhibits' prompts and list, the level made again, checked, and pictured from the gallery on that port (pottery/shots/)
pottery port="8071":
    python3 pottery/exhibits.py
    python3 pottery/make_level.py
    node scripts/cottage/test_level.mjs pottery
    python3 pottery/shots.py --port {{port}}

# Free: the pirate's carpentry studio (carpentry/STUDIO.md): the joinery recipes and the level made again, checked, measured (evidence/efficiency/carpentry*), compared, and pictured from the gallery on that port (carpentry/shots/)
carpentry port="8074":
    python3 carpentry/joinery.py
    python3 carpentry/pieces.py
    python3 carpentry/make_level.py
    node scripts/cottage/test_level.mjs carpentry
    python3 scripts/cottage/efficiency.py carpentry --port {{port}}
    for look in textured flat grain; do python3 scripts/cottage/efficiency.py carpentry --port {{port}} --look $look; done
    python3 carpentry/compare.py
    python3 carpentry/make_level.py
    python3 carpentry/shots.py --port {{port}}

# Free: round four of the carpentry studio, the boardwalk street and the troll's tea shop (carpentry/STUDIO.md): the recipes, the paint sheet (signs and painted false fronts), the cards baked from the cup and pot clusters, the street and its two line-ups, checked, measured (evidence/efficiency/street*), and pictured from the gallery on that port (carpentry/shots/street-*)
street port="8075":
    python3 carpentry/joinery.py
    python3 carpentry/street.py
    python3 carpentry/make_street.py
    for r in teapot-shelves cup-rack table-set-0 table-set-1 table-set-2 troll-set cups-tray; do python3 scripts/cottage/bake_card.py card-$r $r --recipe --sizes 24,16,12,8 --port {{port}}; done
    node scripts/cottage/test_level.mjs street
    python3 scripts/cottage/efficiency.py street-walks-pieces --port {{port}} --zooms board,plan,room --board 8 --views 0,1
    python3 scripts/cottage/efficiency.py street-pieces --port {{port}} --zooms board,plan,room,close,macro --board 8
    for v in 0 1 2 3; do python3 scripts/cottage/efficiency.py street-pieces --port {{port}} --zooms plan,room,close --board 8 --views $v --no-earned --out evidence/efficiency/street-views/v$v; done
    python3 carpentry/street_measure.py --port {{port}}
    python3 scripts/cottage/efficiency.py street --port {{port}} --zooms board,plan,room,close,macro --board 8
    python3 carpentry/street_shots.py --port {{port}}

# Free: the carpentry halls' own makings (round two, carpentry/STUDIO.md): the lighter clean-ups and the ornaments cut from TRELLIS meshes (background Blender, one at a time), the recipes lofted from TRELLIS shapes, and the cards baked from meshes (the gallery on that port). Then `just carpentry`.
carpentry-halls port="8074":
    cd scripts/cottage && python3 -c "import os, meshes; [meshes.clean_one(n + '-far', os.path.join(meshes.RAW, n, 'mesh.glb')) for n in ['carp-figurehead', 'carp-ships-wheel', 'carp-chair-carved', 'carp-capstan', 'carp-arbor-scroll', 'carp-barrel', 'carp-cabriole-leg']]"
    "{{blender_bin}}" -b --factory-startup -P scripts/cottage/cut_ornament.py -- cottage/meshes/carp-chair-carved.glb cottage/meshes/carp-chair-back.glb --above 0.47 2>&1 | grep -E '^CUT|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup -P scripts/cottage/cut_ornament.py -- cottage/meshes/carp-arbor-scroll.glb cottage/meshes/carp-arbor-top.glb --above 0.68 2>&1 | grep -E '^CUT|Error|Traceback'
    python3 scripts/cottage/meshes.py list
    python3 carpentry/loft.py --port {{port}}
    python3 carpentry/joinery.py
    python3 scripts/cottage/bake_card.py card-ships-wheel carp-ships-wheel --fit 0.9,0.334,0.992 --species oak --port {{port}}
    python3 scripts/cottage/bake_card.py card-ships-wheel-2 carp-ships-wheel --fit 0.9,0.334,0.992 --species oak --views 2 --port {{port}}
    python3 scripts/cottage/bake_card.py card-figurehead carp-figurehead --fit 0.691,0.7,1.312 --species painted:cream --port {{port}}
    python3 carpentry/make_level.py

# Free: the carpentry studio's Codex pictures for its TRELLIS pieces (every one, or the ones named) and their contact sheet, carpentry/sheet.jpg
carpentry-draw *names:
    python3 carpentry/pieces.py --draw {{names}}
    python3 carpentry/pieces.py --sheet

# Free: the pottery's Codex pictures (every exhibit, or the ones named) and its labelled contact sheet, pottery/sheet.jpg
pottery-draw *names:
    python3 pottery/exhibits.py --draw {{names}}
    python3 pottery/exhibits.py --sheet

# Free: each exhibit's comparison sheet (the picture, the raw TRELLIS mesh, the Visit bake, the Plan bake), into pottery/compare/; needs the raw meshes
pottery-compare *names:
    python3 pottery/compare.py {{names}}

# Free: the campground level (Theodore's grass, the starting zone) made again from campground/make_level.py, checked, and pictured from the gallery on that port (campground/shots/)
campground port="8070":
    python3 campground/make_level.py
    node scripts/cottage/test_level.mjs campground
    python3 campground/shots.py --port {{port}}

# Free: what each piece's triangles and texels buy on screen, at every zoom preset and view: pixels, triangles and bytes per pixel, the pixels a 12-triangle box would get wrong, colours and contrast, wood coherence (scripts/cottage/efficiency.py; the gallery must be running on that port). Out: evidence/efficiency/<level>/
efficiency level port="8074" *flags:
    python3 scripts/cottage/efficiency.py {{level}} --port {{port}} {{flags}}

# Free: the variants sidebar (gallery/variants.js) in a headless Chrome at desktop and phone width: the cottage's levels, seasons and compares, a run, a set, the world, the look lab, rooms, catalogue, casting and tag; open, fold, pick, step with [ and ] (the gallery must be running on that port). Pictures into evidence/variants/.
variants-check port="8072":
    python3 scripts/variants/test_variants.py --port {{port}} --gpu --shots evidence/variants

# Free: the layering sweep on its own (every view, cutaway and hour, and Santa at every stop), keeping the pictures.
cottage-sweep out="evidence/cottage/sweep" port="8065":
    python3 scripts/cottage/sweep.py --port {{port}} --out {{out}} --check

# Free: the resort's shared catalogue and the showroom level, made again from the rooms branch's engine data and this repo's art table.
catalogue-build:
    node scripts/catalogue/build.mjs
    node scripts/catalogue/test_catalogue.mjs

# Free: draw the cottage's pictures with Codex (every one not drawn yet), and keep small copies for git.
cottage-draw *names:
    python3 scripts/cottage/draw.py {{ if names == "" { "--all" } else { names } }}
    python3 scripts/cottage/sheet.py

# What the cottage's TRELLIS.2 jobs would cost. Sends nothing.
cottage-plan *names:
    python3 scripts/cottage/meshes.py plan {{names}}

# PAID: one TRELLIS.2 job for each named picture (the cap is in scripts/cottage/meshes.py). Then `just cottage-clean`.
cottage-trellis +names:
    python3 scripts/cottage/meshes.py trellis {{names}}

# PAID (2 TRELLIS jobs, about $0.12): the troll and the lizardkin made into walking sprites and put on the street in place of their stand-ins (safe to run again: made meshes are skipped).
street-figures port="8075":
    python3 scripts/cottage/meshes.py plan troll-sheet lizardkin-sheet
    python3 scripts/cottage/meshes.py trellis troll-sheet lizardkin-sheet
    just cottage-figure troll 2.5 1 {{port}}
    just cottage-figure lizardkin 1.9 1 {{port}}
    python3 carpentry/make_street.py
    node scripts/cottage/test_level.mjs street

# Free: round five's dollhouse impostors for the street (carpentry/STUDIO.md): every still thing pictured at each rest
# (about five minutes), the toons' sheets made compact, and the street measured each way against its meshes
# (evidence/efficiency/impostors/, carpentry/shots/impostor-*.png). The gallery must be running on that port.
street-impostors port="8076":
    python3 -u scripts/cottage/bake_impostors.py street --port {{port}}
    python3 scripts/cottage/compact_sprites.py pirate-deckhand troll lizardkin --port {{port}}
    python3 -u carpentry/impostor_measure.py --port {{port}}

# Free: raw meshes to small game pieces (two Blenders at a time), and the list the page reads.
cottage-clean *names:
    python3 scripts/cottage/meshes.py clean {{names}}

# Free: a T-pose figure's raw mesh (cottage/raw/<name>-sheet/mesh.glb) cleaned, given the pipeline's skeleton and walk in a background Blender, and baked into a sprite sheet (needs the gallery on the port).
cottage-figure name height="1.78" lift="1" port="8065":
    mkdir -p cottage/figures/{{name}}/profiles
    "{{blender_bin}}" -b --factory-startup -P scripts/cottage/clean.py -- cottage/raw/{{name}}-sheet/mesh.glb cottage/figures/{{name}}/profiles/lowpoly.glb --tris 3000 --tex 256 --bake 1024 --colours 16 --height {{height}} --picture cottage/pictures/{{name}}-sheet.png --palette-from-picture --project-min 0.8 2>&1 | grep -E '^CLEAN|Error|Traceback'
    "{{blender_bin}}" -b --factory-startup --python-exit-code 1 -P scripts/cottage/rig_figure.py -- cottage/figures/{{name}}/profiles/lowpoly.glb cottage/figures/{{name}}/{{name}}-walk.glb 2>&1 | grep -E '^RIGGED|Error|Traceback'
    python3 scripts/cottage/bake_sprites.py {{name}} cottage/figures/{{name}}/{{name}}-walk.glb --height {{height}} --lift {{lift}} --port {{port}}

# Free: the texture lab. Each piece baked several ways from its raw mesh, pictured beside the raw and measured (evidence/cottage/lab/).
cottage-lab +pieces:
    python3 scripts/cottage/lab.py {{pieces}}
    python3 scripts/cottage/lab.py --table

# Prints the link to send; Ctrl-C closes the tunnel and the page. `just trim-page local` skips the tunnel (this Mac only).
# Free, but PUBLIC while it runs: the trim page (scripts/trim/) on a Cloudflare quick tunnel, for someone elsewhere to upload a GLB and get it back trimmed.
trim-page tunnel="tunnel" port="8090":
    #!/usr/bin/env bash
    set -euo pipefail
    key=$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')
    python3 scripts/trim/server.py --port {{port}} --key "$key" > trim-page.log 2>&1 &
    page=$!
    trap 'kill $page 2>/dev/null' EXIT
    sleep 1
    if [ "{{tunnel}}" = "local" ]; then
        echo "The trim page: http://127.0.0.1:{{port}}/k/$key/"
        wait $page
    else
        cloudflared tunnel --no-autoupdate --url http://127.0.0.1:{{port}} 2>&1 | while IFS= read -r line; do
            if [[ "$line" =~ (https://[a-z0-9-]+\.trycloudflare\.com) ]]; then
                echo; echo "Send this link (anyone with it can upload): ${BASH_REMATCH[1]}/k/$key/"; echo
            fi
        done
    fi

# Free, this Mac only: the simplifier comparison (evidence/simplify/) side by side in 3D, one camera for every panel.
compare-page port="8092":
    python3 scripts/compare_page/server.py --port {{port}}

# Free: the S3 store on the NUC. `just store-key` moves ~/forge.env (from John) into .env and deletes it; `just store-check` runs the checks.
store-key file="~/forge.env" *flags:
    python3 scripts/store/import_key.py {{file}} {{flags}}

store-check:
    python3 scripts/store/forge_store.py selftest
    python3 scripts/store/forge_store.py check

# The resort (#/resort: the pavilion, the tram, the Forge District, inside the Forge building). See resort/NOTES.md.
# Free: the resort on a phone-sized screen in a headless Chrome: each place against the phone budget, a picture of each beat, real keys and thumbs, and a recording of the walk done for you, into evidence/resort/ (starts a gallery of its own unless given a port)
resort-test port="0":
    python3 scripts/resort/test_resort.py --port {{port}}

# Free: bake the resort's people as cards (resort/cards/), from their rigged walking figures (the gallery must be running on that port; needs Chrome)
resort-cards port="8028" *who:
    python3 scripts/resort/bake_cards.py {{who}} --port {{port}}

# Free: light stand-ins of raw TRELLIS meshes for the sculptor's room (resort/rough/; whole and lumpy; Blender, one at a time; reads the raw meshes where they are)
resort-rough *names:
    python3 scripts/resort/standin.py {{names}}

# Free: film the live resort at real speed with real keys and thumbs, and measure the legs against the ground (the gallery must be running on 8094; needs Chrome). e.g. just resort-record out.mp4 --moves "w:2,-:0.5,t0.45:2" --close
resort-record out *args:
    python3 scripts/resort/record.py {{out}} {{args}}

# Free: list what the resort page may load (resort/manifest.json)
resort-manifest:
    python3 scripts/resort/manifest.py

# What the resort's TRELLIS.2 jobs would cost, and how much of its grant is used. Sends nothing. (PAID: python3 resort/pieces.py --trellis NAME…)
resort-plan *names:
    python3 resort/pieces.py --plan {{names}}
