"""
agent.py - Main Orchestrator for General-Purpose Script-to-Video Production

Coordinates the end-to-end automated video production pipeline:
- Phase 1: Script Ingestion & Validation (modules/script_ingest.py)
- Phase 2: Voiceover Synthesis (FameSpeak TTS - modules/tts_gen.py)
- Phase 3: Dynamic Scene Image Generation (Agnes AI / Pollinations - modules/image_gen.py)
- Phase 4: Animated Captions & Word-Level Timestamps (Groq Whisper - modules/caption_gen.py)
- Phase 5: Ken Burns Video Assembly & Muxing (FFmpeg - modules/video_assembler.py)
- Phase 6: Live Telemetry & Progress Streaming (modules/progress_tracker.py)
"""

import sys
import copy
import argparse
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Reconfigure stdout/stderr for UTF-8 compatibility on Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Ensure local environment variables are loaded
load_dotenv()

from modules.script_ingest import ingest_script, slugify
from modules.tts_gen import generate_voiceover
from modules.image_gen import generate_all_images, STYLE_SUFFIX_MAP
from modules.caption_gen import generate_captions
from modules.video_assembler import assemble_video, get_audio_duration
from modules.progress_tracker import ProgressTracker, global_tracker


def load_config(config_path: str = "config.yaml") -> dict:
    """
    Load configuration settings from config.yaml.
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_runtime_config(base_config: dict, overrides: dict) -> dict:
    """
    Build a runtime configuration by deep-copying base_config
    and applying user overrides for Visual Style, Voice, Language, and Format.
    """
    cfg = copy.deepcopy(base_config or {})
    if not overrides:
        return cfg

    project_name = overrides.get("project_name", "custom_video_production")
    visual_style = overrides.get("visual_style", "Cinematic")
    voice = overrides.get("voice", "Auto")
    language = overrides.get("language", "Auto")
    video_format = str(overrides.get("format", "landscape")).lower()
    image_provider = str(overrides.get("image_provider", overrides.get("provider", "agnes"))).lower()

    cfg["project_name"] = project_name
    cfg["visual_style"] = visual_style
    cfg["format"] = video_format
    cfg["image_provider"] = image_provider

    # Visual Style & Image Provider
    cfg["images"] = cfg.get("images", {})
    cfg["images"]["provider"] = image_provider
    cfg["images"]["style_suffix"] = STYLE_SUFFIX_MAP.get(visual_style, STYLE_SUFFIX_MAP["Cinematic"])

    # Format & Resolution (Default: Landscape 16:9)
    cfg["video"] = cfg.get("video", {})
    cfg["captions"] = cfg.get("captions", {})
    if "vertical" in video_format or "9:16" in video_format or "9x16" in video_format:
        cfg["video"]["output_resolution"] = "720x1280"
        cfg["images"]["resolution"] = "576x1024"
        cfg["captions"]["font_size"] = 28
        cfg["captions"]["margin_vertical"] = 220
    else:
        cfg["video"]["output_resolution"] = "1280x720"
        cfg["images"]["resolution"] = "1024x576"
        cfg["captions"]["font_size"] = 32
        cfg["captions"]["margin_vertical"] = 65

    # TTS Voice & Language
    cfg["tts"] = cfg.get("tts", {})
    if voice and voice.lower() not in ("auto", "none"):
        cfg["tts"]["voice_id"] = voice
        cfg["tts"]["voice_style"] = voice
    else:
        cfg["tts"]["voice_id"] = "Auto"
        cfg["tts"]["voice_style"] = "Auto"


    if language and language.lower() not in ("auto", "none"):
        cfg["tts"]["language"] = language
    else:
        cfg["tts"]["language"] = "Auto"

    return cfg


def produce_video(
    project_name: str,
    raw_script_text: str,
    config: Optional[Dict[str, Any]] = None,
    config_path: str = "config.yaml",
    tracker: Optional[ProgressTracker] = None
) -> Path:
    """
    Execute the end-to-end Script-to-Video production pipeline:
    1. Ingest & validate user-supplied script
    2. Synthesize voiceover audio
    3. Calculate dynamic image count and pacing based on actual audio duration
    4. Generate visual scene shots & illustrations
    5. Generate animated captions (.ass)
    6. Assemble video with Ken Burns motion & subtitle burn-in

    Args:
        project_name: Name of the project (used for folder slug).
        raw_script_text: User-provided narration script text.
        config: Optional runtime configuration dictionary.
        config_path: Path to YAML config file (used if config is None).
        tracker: Optional ProgressTracker instance for live progress streaming.

    Returns:
        Path to the finished final_video.mp4.
    """
    if config is None:
        config = load_config(config_path)

    visual_style = config.get("visual_style", "Cinematic")
    video_format = config.get("format", "landscape")

    if tracker and not tracker.is_running:
        tracker.start_production(
            project_name=project_name,
            visual_style=visual_style,
            format_name=video_format.capitalize()
        )

    print("=" * 70)
    print("[*] SCRIPT-TO-VIDEO PRODUCTION PIPELINE")
    print("=" * 70)
    print(f"[-] Project Name : {project_name}")
    print(f"[-] Visual Style : {visual_style}")
    print(f"[-] Voice ID     : {config.get('tts', {}).get('voice_style', 'Auto')}")
    print(f"[-] Language     : {config.get('tts', {}).get('language', 'Auto')}")
    print(f"[-] Format       : {config.get('video', {}).get('output_resolution', '1280x720')} ({video_format})")
    print("=" * 70)

    slug = slugify(project_name)
    output_dir = Path("output") / slug
    output_dir.mkdir(parents=True, exist_ok=True)
    voiceover_path = output_dir / "voiceover.mp3"

    try:
        # =========================================================================
        # PHASE 1: SCRIPT INGESTION & VALIDATION
        # =========================================================================
        print("\n" + "-" * 70)
        print("[*] PHASE 1: SCRIPT INGESTION & VALIDATION")
        print("-" * 70)

        ingest_data = ingest_script(
            raw_text=raw_script_text,
            project_name=project_name,
            config=config,
            output_dir=output_dir,
            tracker=tracker
        )
        script_text = ingest_data["script_text"]
        word_count = ingest_data["word_count"]
        est_duration = ingest_data["estimated_duration_minutes"]
        script_path = Path(ingest_data["saved_path"])

        print(f"[+] Cleaned Script Word Count : {word_count:,} spoken words")
        print(f"[+] Estimated Narration Time  : ~{est_duration:.1f} minutes")
        print(f"[+] Section Markers Detected  : {ingest_data['has_markers']}")
        print(f"[+] Saved Script File         : {script_path}")

        # =========================================================================
        # PHASE 2: VOICEOVER SYNTHESIS
        # =========================================================================
        tts_provider_name = config.get("tts", {}).get("provider", "edge_tts").upper()
        print("\n" + "-" * 70)
        print(f"[*] PHASE 2: VOICEOVER SYNTHESIS ({tts_provider_name})")
        print("-" * 70)

        if voiceover_path.exists() and voiceover_path.stat().st_size > 10000:
            print(f"[+] Existing voiceover found at {voiceover_path} ({voiceover_path.stat().st_size:,} bytes). Reusing voiceover.")
            if tracker:
                tracker.mark_done("voice", f"Reused existing voiceover ({voiceover_path.stat().st_size / (1024*1024):.2f} MB).")
        else:
            generated_voiceover = generate_voiceover(
                script_text=script_text,
                config=config,
                output_dir=str(output_dir),
                tracker=tracker
            )
            voiceover_path = Path(generated_voiceover)

        # =========================================================================
        # DYNAMIC PACING & IMAGE COUNT CALCULATION
        # =========================================================================
        voiceover_duration_seconds = get_audio_duration(voiceover_path)
        pacing_cfg = config.get("pacing", {})
        target_avg = float(pacing_cfg.get("target_avg_seconds_per_image", 7.0))
        min_imgs = int(pacing_cfg.get("min_images", 20))
        max_imgs = int(pacing_cfg.get("max_images", 220))

        dynamic_images_count = max(min_imgs, min(max_imgs, int(round(voiceover_duration_seconds / target_avg))))
        config["images"] = config.get("images", {})
        config["images"]["images_per_video"] = dynamic_images_count

        print("\n" + "-" * 70)
        print("[*] DYNAMIC IMAGE COUNT & PACING COMPUTATION")
        print("-" * 70)
        print(f"[-] Measured Audio Duration : {voiceover_duration_seconds:.2f}s ({voiceover_duration_seconds / 60:.2f} mins)")
        print(f"[-] Target Avg Pacing       : {target_avg:.1f} seconds per image")
        print(f"[-] Computed Images Count   : {dynamic_images_count} shots (clamped [{min_imgs}, {max_imgs}])")
        print(f"[-] Effective Avg Duration  : {voiceover_duration_seconds / dynamic_images_count:.2f}s per shot")
        print("-" * 70)

        # =========================================================================
        # PHASE 3: IMAGE GENERATION
        # =========================================================================
        image_provider = config.get("images", {}).get("provider", "agnes").upper()
        print("\n" + "-" * 70)
        print(f"[*] PHASE 3: SCENE SHOTS & IMAGE GENERATION ({image_provider} API)")
        print("-" * 70)

        image_paths = generate_all_images(
            script_text=script_text,
            config=config,
            output_dir=str(output_dir),
            tracker=tracker
        )

        # =========================================================================
        # PHASE 4: CAPTION GENERATION (Groq Whisper + ASS Styling)
        # =========================================================================
        print("\n" + "-" * 70)
        print("[*] PHASE 4: ANIMATED CAPTIONS (Groq Whisper + ASS Styling)")
        print("-" * 70)

        captions_path = generate_captions(
            audio_path=str(voiceover_path),
            config=config,
            output_dir=str(output_dir),
            tracker=tracker
        )

        # =========================================================================
        # PHASE 5: VIDEO ASSEMBLY (FFmpeg Concat & Subtitle Burn-In)
        # =========================================================================
        print("\n" + "-" * 70)
        print("[*] PHASE 5: VIDEO ASSEMBLY & RENDERING (FFmpeg)")
        print("-" * 70)

        final_video_path = assemble_video(
            output_dir=output_dir,
            config=config,
            tracker=tracker
        )

        if tracker:
            tracker.finish_production(str(final_video_path))

        final_duration = get_audio_duration(final_video_path)
        print("\n" + "=" * 70)
        print("[+] SCRIPT-TO-VIDEO PIPELINE EXECUTION COMPLETE")
        print("=" * 70)
        print(f"[+] Script File     : {script_path} ({word_count:,} words)")
        print(f"[+] Voiceover File  : {voiceover_path} ({voiceover_duration_seconds:.1f}s)")
        print(f"[+] Images Generated: {len(image_paths)} images in {output_dir / 'images'}")
        print(f"[+] Captions File   : {captions_path}")
        print(f"[+] Final Video     : {final_video_path} ({final_duration:.1f}s)")
        print("=" * 70)

        return final_video_path

    except Exception as e:
        if tracker:
            active_p = tracker.active_phase or "assembly"
            tracker.mark_error(active_p, str(e))
        raise


def main():
    """
    CLI Entrypoint for General-Purpose Script-to-Video Production.
    """
    parser = argparse.ArgumentParser(
        description="Uncovered Power Agent - General-Purpose Script-to-Video Production Platform"
    )
    parser.add_argument(
        "--project-name",
        type=str,
        default="",
        help="Project Name (used for folder naming)"
    )
    parser.add_argument(
        "--script",
        type=str,
        default="",
        help="Raw narration script text string"
    )
    parser.add_argument(
        "--script-file",
        type=str,
        default="",
        help="Path to a text file containing the narration script"
    )
    parser.add_argument(
        "--style",
        "--visual-style",
        type=str,
        default="Cinematic",
        help="Visual Style ('Cinematic', 'Realistic', 'Vintage/Documentary', 'Illustrated/Animated', 'Minimalist')"
    )
    parser.add_argument(
        "--format",
        type=str,
        default="landscape",
        choices=["landscape", "vertical"],
        help="Video format: 'landscape' (16:9 default) or 'vertical' (9:16)"
    )
    parser.add_argument(
        "--voice",
        type=str,
        default="Auto",
        help="Voice ID or 'Auto'"
    )
    parser.add_argument(
        "--language",
        type=str,
        default="Auto",
        help="Language code / name or 'Auto'"
    )
    parser.add_argument(
        "--provider",
        "--image-provider",
        type=str,
        default="agnes",
        choices=["agnes", "pollinations", "huggingface"],
        help="Image generation provider ('agnes', 'pollinations', 'huggingface')"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to YAML config file"
    )

    args = parser.parse_args()

    # Determine script text
    raw_script = ""
    if args.script_file:
        sf = Path(args.script_file)
        if not sf.exists():
            print(f"[!] Error: Script file not found: {args.script_file}", file=sys.stderr)
            sys.exit(1)
        raw_script = sf.read_text(encoding="utf-8")
    elif args.script:
        raw_script = args.script

    if not raw_script.strip() and args.project_name.strip():
        slug_check = slugify(args.project_name.strip())
        existing_script = Path("output") / slug_check / "script.txt"
        if existing_script.exists():
            print(f"[+] Resuming existing project '{args.project_name}': loaded cached script from {existing_script}")
            raw_script = existing_script.read_text(encoding="utf-8")

    if not raw_script.strip():
        print("[!] Error: You must supply a narration script via --script or --script-file.", file=sys.stderr)
        sys.exit(1)

    project_name = args.project_name.strip()
    if not project_name:
        if args.script_file:
            project_name = Path(args.script_file).stem
        else:
            project_name = "custom_video_production"

    base_config = load_config(args.config)
    overrides = {
        "project_name": project_name,
        "visual_style": args.style,
        "voice": args.voice,
        "language": args.language,
        "format": args.format,
        "image_provider": args.provider
    }

    runtime_config = build_runtime_config(base_config, overrides)

    try:
        produce_video(
            project_name=project_name,
            raw_script_text=raw_script,
            config=runtime_config,
            tracker=global_tracker
        )
    except Exception as e:
        print(f"\n[!] Pipeline execution failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
