import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from openai import APIConnectionError, APIStatusError, RateLimitError

from .ai import AIConfigurationError, get_guest_reply


def index(request):
    return render(request, "booking/index.html", {"model_name": settings.OPENROUTER_MODEL})


@require_POST
def answer(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Некорректный запрос."}, status=400)

    message = payload.get("message", "")
    passport_received = payload.get("passport_received")

    if not isinstance(message, str) or not message.strip():
        return JsonResponse({"error": "Введите сообщение гостя."}, status=400)
    if len(message) > 1000:
        return JsonResponse({"error": "Сообщение слишком длинное."}, status=400)
    if not isinstance(passport_received, bool):
        return JsonResponse({"error": "Не выбран статус паспорта."}, status=400)

    try:
        reply = get_guest_reply(message.strip(), passport_received)
    except AIConfigurationError as exc:
        return JsonResponse({"error": str(exc)}, status=503)
    except RateLimitError:
        return JsonResponse(
            {"error": "Лимит запросов к модели временно исчерпан. Попробуйте чуть позже."},
            status=503,
        )
    except APIConnectionError:
        return JsonResponse(
            {"error": "Не удалось связаться с языковой моделью. Попробуйте ещё раз."},
            status=502,
        )
    except APIStatusError:
        return JsonResponse(
            {"error": "Сервис языковой модели временно недоступен."},
            status=502,
        )
    except Exception:
        return JsonResponse({"error": "Не удалось получить ответ ИИ."}, status=500)

    return JsonResponse({"answer": reply, "model": settings.OPENROUTER_MODEL})
