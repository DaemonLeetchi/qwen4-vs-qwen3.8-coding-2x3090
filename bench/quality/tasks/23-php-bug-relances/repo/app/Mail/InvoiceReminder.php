<?php

namespace App\Mail;

use App\Models\Customer;
use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Mail\Mailables\Envelope;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Collection;

class InvoiceReminder extends Mailable
{
    use Queueable, SerializesModels;

    public function __construct(
        public Customer $customer,
        public Collection $invoices,
        public int $totalCents,
    ) {}

    public function envelope(): Envelope
    {
        return new Envelope(subject: 'Factures en attente de règlement');
    }

    public function content(): Content
    {
        return new Content(view: 'mail.invoice-reminder');
    }
}
