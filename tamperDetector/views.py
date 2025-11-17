from django.shortcuts import render

from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import os
import uuid
from datetime import datetime
from django.conf import settings
import logging
from .tampercheck import tamperCheck
from rest_framework.decorators import api_view
from rest_framework.response import Response

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

TEMP_DIR = os.path.join(settings.BASE_DIR, "temp_uploads")

@api_view(['POST'])
def tamperDetection(request):
    """Detect tampering/forgery in document images."""
    logger.info("Tamper detection endpoint called.")

    if request.method != 'POST':
        logger.warning("Invalid request method: %s", request.method)
        return Response(
            'Only POST method is allowed',
            status=405
        )

    image_file = request.FILES.get('image')
    if not image_file:
        logger.warning("Missing required field: image")
        return Response(
            "Field 'image' is required",
            status=400
        )

    # # ✅ FIX #7: Validate file
    # is_valid, msg = validate_file(image_file, ALLOWED_EXTENSIONS)
    # if not is_valid:
        # logger.warning("Invalid image file: %s", msg)
        # return Response.errorMessageFormatter(msg, statusCode=400)

    file_path = None
    try:
        # ✅ FIX #9: Use absolute path and settings
        os.makedirs(TEMP_DIR, exist_ok=True)
        
        ext = os.path.splitext(image_file.name)[1].lower()
        filename = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(TEMP_DIR, filename)

        logger.debug("Saving uploaded file to: %s", file_path)
        
        # Write file in chunks
        with open(file_path, 'wb+') as destination:
            for chunk in image_file.chunks():
                destination.write(chunk)

        logger.info("File saved successfully: %s", filename)

        # Process with tamper detection
        result = tamperCheck(
            file_path,
            output_folder="tamperFolder",
            case_number="N/A",
            document_type="Document"
        )

        if result is None:
            logger.warning("Tamper detection returned None for file: %s", filename)
            return Response([{
                "tamper_status": "Detection failed or unreadable image",
                "document_type": "Unknown",
                "confidence": "0%"
            }])

        logger.info("Tamper detection completed: %s", result.get('tamper_status'))
        return Response([result])

    except Exception as e:
        logger.exception("Exception during tamper detection: %s", str(e))
        return Response(
            f"Tamper detection failed: {str(e)}",
            status=500
        )

    finally:
        # ✅ FIX #9: Proper cleanup
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info("Temporary file deleted: %s", file_path)
            except Exception as cleanup_error:
                logger.warning("Could not delete temp file %s: %s", file_path, cleanup_error)