<?php

namespace App\Http\Requests;

use App\Models\Event;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;
use Illuminate\Validation\Validator;

class StoreRegistrationRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    protected function prepareForValidation(): void
    {
        $merge = [];
        if (is_string($this->input('email'))) {
            $merge['email'] = mb_strtolower(trim($this->input('email')));
        }
        if (is_string($this->input('phone'))) {
            $merge['phone'] = preg_replace('/[\s.\-]/', '', $this->input('phone'));
        }
        $this->merge($merge);
    }

    public function rules(): array
    {
        /** @var Event $event */
        $event = $this->route('event');

        return [
            'name' => ['required', 'string', 'min:2', 'max:100'],
            'email' => [
                'required', 'string', 'email',
                Rule::unique('registrations', 'email')->where('event_id', $event->id),
            ],
            'phone' => ['nullable', 'string', 'regex:/^0\d{9}$/'],
        ];
    }

    public function after(): array
    {
        return [
            function (Validator $validator) {
                /** @var Event $event */
                $event = $this->route('event');
                if ($event->starts_at->isPast()) {
                    $validator->errors()->add('event', "L'événement a déjà commencé.");
                } elseif ($event->registrations()->count() >= $event->capacity) {
                    $validator->errors()->add('event', 'Événement complet.');
                }
            },
        ];
    }
}
