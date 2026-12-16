import json

def json_events(lines):
    data = []
    for line in lines:
        if not line:
            if data:
                yield json.loads("\n".join(data))
                data.clear()
            continue
        field, _, value = line.partition(":")
        if field == "data":
            data.append(value[1:] if value.startswith(" ") else value)

if __name__ == "__main__":
    lines = [": keepalive", 'data: {"type":"response.output_text.delta",',
             'data: "delta":"Hi"}', "", 'data: {"unfinished":true}']
    event, = json_events(lines)
    print(event["type"], event["delta"])
