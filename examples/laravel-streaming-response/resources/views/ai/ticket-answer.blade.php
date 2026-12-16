<h1>{{ $ticket->subject }}</h1>
<button id="draft">Draft an answer</button>
<pre id="answer"></pre>

<script>
document.getElementById('draft').addEventListener('click', async () => {
    const output = document.getElementById('answer');
    const response = await fetch({{ Js::from(route('ai.tickets.answer-stream', $ticket)) }}, {
        method: 'POST',
        headers: { 'X-CSRF-TOKEN': {{ Js::from(csrf_token()) }}, 'Accept': 'text/event-stream' },
    });
    if (!response.ok) {
        output.textContent = 'Request failed: ' + response.status; // for example 403, 419 or 429
        return;
    }
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = '';
    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += value;
        const events = buffer.split('\n\n');
        buffer = events.pop(); // keep an incomplete event for the next chunk
        for (const event of events) {
            const data = event.replace(/^data: /, '');
            if (data === '[DONE]') return;
            const payload = JSON.parse(data);
            if (payload.type === 'text_delta') output.textContent += payload.delta; // text, never HTML
        }
    }
});
</script>
