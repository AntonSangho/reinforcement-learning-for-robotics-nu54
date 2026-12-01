import asyncio, sys, time
from bleak import BleakScanner, BleakClient
RX="6e400002-b5a3-f393-e0a9-e50e24dcca9e"
TX="6e400003-b5a3-f393-e0a9-e50e24dcca9e"
CMD=sys.argv[1]; OUT=sys.argv[2]
buf=bytearray(); last=[time.time()]
def on(_,d): buf.extend(d); last[0]=time.time()
async def main():
    dev=await BleakScanner.find_device_by_name("NU54-BAL", timeout=15)
    print("found",dev,flush=True)
    async with BleakClient(dev) as c:
        await c.start_notify(TX,on); await asyncio.sleep(0.8)
        buf.clear(); t0=time.time()
        await c.write_gatt_char(RX,(CMD+"\n").encode(),response=True)
        while time.time()-t0<30:
            await asyncio.sleep(0.1)
            if b"\nend\n" in buf or buf.endswith(b"end\n"): break
        print(f"{len(buf)} bytes, {buf.count(b'\n')} lines, {time.time()-t0:.1f}s, end={b'end' in buf}",flush=True)
    open(OUT,"wb").write(bytes(buf))
asyncio.run(main())
