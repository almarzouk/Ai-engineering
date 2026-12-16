<?php

namespace App\Ai\Support;

use App\Ai\Agents\SupportAgent;
use Illuminate\Contracts\Queue\ShouldBeUnique;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\Backoff;
use Illuminate\Queue\Attributes\MaxExceptions;
use Illuminate\Queue\Attributes\Timeout;
use Illuminate\Queue\Attributes\Tries;
use Illuminate\Queue\Attributes\UniqueFor;
use Illuminate\Support\Facades\RateLimiter;
use Throwable;

#[Tries(10)] // every release by the rate limiter also counts as an attempt
#[MaxExceptions(3)] // fail after the third exception
#[Backoff([10, 60])]
#[Timeout(75)]
#[UniqueFor(600)]
class DraftTicketReply implements ShouldBeUnique, ShouldQueue
{
    use Queueable;

    public const CALLS_PER_MINUTE = 20; // example value: the provider limit you are allowed to use

    public function __construct(public SupportTicket $ticket) {}

    public function uniqueId(): string
    {
        return (string) $this->ticket->id;
    }

    public function handle(): void
    {
        $key = 'draft:'.$this->ticket->id;

        if (TicketReply::where('idempotency_key', $key)->exists()) {
            $this->ticket->update(['status' => 'draft_ready']); // an earlier attempt saved the draft: do not call the model again

            return;
        }

        $limiter = 'ai-provider:'.(config('ai-lab.provider') ?? config('ai.default'));
        if (RateLimiter::tooManyAttempts($limiter, self::CALLS_PER_MINUTE)) {
            $this->release(RateLimiter::availableIn($limiter));

            return;
        }
        RateLimiter::hit($limiter, 60);

        $draft = (new SupportAgent)->prompt(
            "Draft a reply to this support ticket.\nSubject: {$this->ticket->subject}\n\n{$this->ticket->body}"
        );

        $this->ticket->replies()->firstOrCreate(
            ['idempotency_key' => $key],
            ['source' => 'ai_draft', 'body' => $draft->text],
        );
        $this->ticket->update(['status' => 'draft_ready']);
    }

    public function failed(?Throwable $exception): void
    {
        $this->ticket->update(['status' => 'needs_human']);
    }
}
