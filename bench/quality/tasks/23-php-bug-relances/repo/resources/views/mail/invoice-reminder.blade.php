<p>Bonjour {{ $customer->name }},</p>
<p>Sauf erreur de notre part, les factures suivantes restent impayées :</p>
<ul>
@foreach ($invoices as $invoice)
    <li>{{ $invoice->number }} — échéance {{ $invoice->due_date->format('d/m/Y') }} — {{ number_format($invoice->amount_cents / 100, 2, ',', ' ') }} €</li>
@endforeach
</ul>
<p>Total : {{ number_format($totalCents / 100, 2, ',', ' ') }} €</p>
