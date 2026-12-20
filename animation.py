      - name: Render every storyboard scene in Blender
        shell: bash
        run: |
          set -euo pipefail

          mkdir -p output/videos

          scene_count=$(python -c "import json; print(len(json.load(open('output/storyboard.json', encoding='utf-8'))['scenes']))")

          if [[ "$scene_count" -lt 1 ]]; then
            echo "ERROR: storyboard contains no scenes"
            exit 1
          fi

          for scene_index in $(seq 1 "$scene_count"); do
            output_file="output/videos/scene_${scene_index}.mp4"

            rm -f "$output_file"

            echo "======================================"
            echo "Rendering scene ${scene_index}/${scene_count}"
            echo "======================================"

            blender -b --python-exit-code 1 --python animation.py -- "$scene_index"

            if [[ ! -s "$output_file" ]]; then
              echo "ERROR: Blender did not create $output_file"
              find output -maxdepth 4 -type f -printf '%p (%s bytes)\n' | sort || true
              exit 1
            fi

            echo "SUCCESS: $output_file"
          done