from pathlib import Path
import subprocess

def create_voice():
    script_path = Path("output/script.txt")
    output_path = Path("output/voice.wav")

    if not script_path.exists():
        raise FileNotFoundError("script.txt not found")

    text = script_path.read_text(encoding="utf-8")

    subprocess.run(
        [
            "piper",
            "--model", "fa_IR-amir-medium",
            "--output_file", str(output_path)
        ],
        input=text,
        text=True,
        check=True
    )

    print("Persian voice generated successfully!")

if __name__ == "__main__":
    create_voice()