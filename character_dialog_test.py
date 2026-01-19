def process_character_dialog_json(json_input):
    """
    Extended: supports expression-based SSML tone control
    and multi-dialog scene JSON
    """
    try:
        tts = initialize_polly()

        # Accept string or dict
        if isinstance(json_input, str):
            data = json.loads(json_input)
        else:
            data = json_input

        # Handle scene JSON with multiple dialogs
        if "dialogs" in data:
            audio_outputs = []

            for entry in data["dialogs"]:
                character = entry.get("character", "").lower()
                dialog = entry.get("dialog", "")
                expression = entry.get("expression", "").lower()

                # SSML mapping
                if expression == "happy":
                    ssml_dialog = f"""
                                    <speak>
                                    <prosody rate="medium" pitch="+8%">
                                        {dialog}
                                    </prosody>
                                    </speak>
                                """
                elif expression == "sad":
                    ssml_dialog = f"""
                                    <speak>
                                    <prosody rate="slow" pitch="-5%">
                                        {dialog}
                                    </prosody>
                                    </speak>
                                """
                else:
                    # default fallback
                    ssml_dialog = f"<speak>{dialog}</speak>"

                # Build request JSON PollyTTS expects
                payload = {
                    "character": character,
                    "dialog": ssml_dialog,
                    "ssml": True
                }

                audio = tts.process_dialog_json(payload)
                audio_outputs.append(audio)

            return audio_outputs

        # ---- Single dialog mode (old behaviour but with emotion support) ----
        character = data.get("character", "").lower()
        dialog = data.get("dialog", "")
        expression = data.get("expression", "").lower()

        if expression == "happy":
            ssml_dialog = f"""
                            <speak>
                            <prosody rate="medium" pitch="+8%">
                                {dialog}
                            </prosody>
                            </speak>
                        """
        elif expression == "sad":
            ssml_dialog = f"""
                            <speak>
                            <prosody rate="slow" pitch="-5%">
                                {dialog}
                            </prosody>
                            </speak>
                        """
        else:
            ssml_dialog = f"<speak>{dialog}</speak>"

        payload = {
            "character": character,
            "dialog": ssml_dialog,
            "ssml": True
        }

        return tts.process_dialog_json(payload)

    except Exception as e:
        print(f"❌ Error processing dialog: {e}")
        return None
