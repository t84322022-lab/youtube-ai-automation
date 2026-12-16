
name: YouTube AI Automation

on:
  workflow_dispatch:
  schedule:
    - cron: "0 8 * * *"

jobs:
  generate:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install Blender
        run: |
          sudo apt-get update
          sudo apt-get install -y blender
          blender --version

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Generate script and storyboard
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
        run: python main.py

      - name: Generate Persian narration
        run: python voice.py

      - name: Render six 3D scenes
        run: |
          for i in 1 2 3 4 5 6
          do
            echo "Rendering scene $i"
            blender -b --python animation.py -- $i
          done

      - name: Create final video
        run: python video.py

      - name: Save generated files
        uses: actions/upload-artifact@v4
        with:
          name: youtube-output
          path: output/
