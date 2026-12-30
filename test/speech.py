"""Runs in the container: the server has to answer and speak with the real model."""

import asyncio

from wyoming.client import AsyncTcpClient
from wyoming.info import Describe, Info
from wyoming.tts import Synthesize


async def connect() -> AsyncTcpClient:
    for _ in range(180):
        try:
            client = AsyncTcpClient("127.0.0.1", 10220)
            await client.connect()
            return client
        except OSError:
            await asyncio.sleep(1)
    raise SystemExit("The server did not start")


async def main() -> None:
    client = await connect()
    await client.write_event(Describe().event())
    assert len(Info.from_event(await client.read_event()).tts[0].voices) == 6
    await client.write_event(Synthesize(text="W salonie jest 21,5°C. Na dworze pada deszcz.").event())
    size, rate = 0, 1
    while (event := await asyncio.wait_for(client.read_event(), 60)).type != "audio-stop":
        rate = event.data.get("rate", rate)
        size += len(event.payload or b"")
    seconds = size / 2 / rate
    print(f"Speech: {seconds:.1f} s")
    assert 1 < seconds < 15, "Unexpected speech length"


asyncio.run(main())
