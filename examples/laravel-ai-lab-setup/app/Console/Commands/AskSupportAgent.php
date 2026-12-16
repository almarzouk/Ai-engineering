<?php

namespace App\Console\Commands;

use App\Ai\Agents\SupportAgent;
use Illuminate\Console\Attributes\Description;
use Illuminate\Console\Attributes\Signature;
use Illuminate\Console\Command;
use Illuminate\Http\Client\RequestException;
use Laravel\Ai\Exceptions\AiException;

#[Signature('support:ask {question : The customer question}')]
#[Description('Send one support question to the configured model')]
class AskSupportAgent extends Command
{
    public function handle(): int
    {
        try {
            $response = (new SupportAgent)->prompt($this->argument('question'));
        } catch (AiException|RequestException $e) {
            $this->error('Model call failed: '.str($e->getMessage())->squish()->limit(200));

            return self::FAILURE;
        }

        $this->line('answer: '.trim($response->text));
        $this->line("provider: {$response->meta->provider}, model: {$response->meta->model}");
        $this->line("tokens: {$response->usage->inputTokens} in + {$response->usage->outputTokens} out");

        return self::SUCCESS;
    }
}
