"""Local checks without the model, desktop or user database."""
from contextlib import closing
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

CHAT = Path(__file__).resolve().parents[1] / "app/chat"
spec = importlib.util.spec_from_file_location("gemma", CHAT / "gemma.py")
gemma = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gemma)


class ChatTests(unittest.TestCase):
    def test_memory(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, XDG_DATA_HOME=tmp):
            with closing(gemma.open_memory()) as db:
                self.assertEqual(gemma.history(db), [])
                for n in range(8):
                    gemma.remember(db, f"Вопрос №{n}", f"Ответ №{n}")
            with closing(gemma.open_memory()) as db:
                rows = gemma.history(db)
                self.assertEqual(len(rows), 10)
                self.assertEqual([x["role"] for x in rows], ["user", "assistant"] * 5)
                self.assertEqual(rows[0]["content"], "Вопрос №3")
                self.assertEqual(rows[-1]["content"], "Ответ №7")

    def test_context(self):
        request = dict(text="Продолжай", prompt="Говори кратко")
        previous = [dict(role=r, content=str(n)) for n in range(5) for r in ("user", "assistant")]

        def fake_post(conn, endpoint, **params):
            if endpoint == "/apply-template":
                return io.StringIO(json.dumps({"prompt": len(params["messages"])}))
            count = gemma.CONTEXT if params["content"] > 10 else 200
            return io.StringIO(json.dumps({"tokens": [1] * count}))

        with patch.object(gemma, "post", fake_post):
            context = gemma.messages(None, request, previous)
        self.assertEqual(context[0], dict(role="system", content=request["prompt"]))
        self.assertEqual(context[1:-1], previous[2:])
        self.assertEqual(context[-1], dict(role="user", content=request["text"]))

    def test_stream(self):
        events = []
        def chunk(**kwargs):
            return b"data: " + json.dumps(kwargs).encode() + b"\n"
        data = [chunk(choices=[{"delta": {"reasoning_content": "hidden"}}]),
                chunk(choices=[{"delta": {"content": "Привет!"}}],
                      timings=dict(cache_n=16, prompt_n=4, predicted_n=2, predicted_per_second=17.8)),
                chunk(choices=[], usage=dict(total_tokens=23))]
        with patch.object(gemma, "emit", lambda **event: events.append(event)):
            self.assertEqual(gemma.stream(data + [b"data: [DONE]"]), "Привет!")
            self.assertEqual(events, [dict(delta="Привет!", tokens=22, speed=17.8), dict(tokens=23)])
            with self.assertRaises(RuntimeError):
                gemma.stream(data)

    def test_notes(self):
        samples = set()
        for n in range(5):
            with wave.open(str(CHAT / f"voice{n}.wav"), "rb") as wav:
                self.assertEqual((wav.getnchannels(), wav.getsampwidth()), (1, 2))
                self.assertLess(wav.getnframes() / wav.getframerate(), .1)
                samples.add(wav.readframes(wav.getnframes()))
        self.assertEqual(len(samples), 5)


if __name__ == "__main__":
    unittest.main()
