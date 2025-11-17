import os
import cv2
import logging
from ultralytics import YOLO
import base64
from django.conf import settings


logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


# ✅ FIX #4: Validate model path exists
MODEL_PATH = r'E:\AICS\tamperingDetection_api\tamperDetection_api\tamperingModel\ImageTamperedDetection_v2.pt'

def validate_model_exists():
    """Check if YOLO model exists."""
    if not os.path.exists(MODEL_PATH):
        logger.error("YOLO model not found at: %s", MODEL_PATH)
        raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")
    return True

# Validate model on startup
try:
    validate_model_exists()
except FileNotFoundError as e:
    logger.error("Critical error: %s", str(e))

# Initialize Azure OpenAI client
def get_azure_client():
    """Initialize Azure OpenAI client with validation."""
    if not AZURE_OPENAI_KEY or not AZURE_OPENAI_ENDPOINT:
        logger.error("Azure OpenAI credentials not configured")
        raise ValueError("Azure OpenAI credentials missing in settings")
    
    return AzureOpenAI(
        api_key=AZURE_OPENAI_KEY,
        api_version=AZURE_OPENAI_API_VERSION,
        azure_endpoint=AZURE_OPENAI_ENDPOINT
    )

# Threshold for tamper confidence classification
TAMPER_CONFIDENCE_THRESHOLD = 0.5

def getTamperingFindings(original_image_path: str) -> list:
    """
    Uses Azure OpenAI GPT-4o to analyze document tampering.
    
    Args:
        original_image_path: Path to the document image
        
    Returns:
        list: Findings from AI analysis
    """
    
    prompt = """
You are a document forgery detection AI specializing in identifying only very obvious, visually undeniable tampering.  

Your task is to analyze the provided document image and report tampering ONLY if there is clear, visible, and irrefutable evidence.  

### Rules for Detection:
- Flag tampering ONLY if a section has a completely different font style, weight, size, or alignment compared to the rest of the field.  
- Flag ONLY if there is clear cut-and-paste evidence (misaligned text, inconsistent background, visible box edges, blur patches, erasure marks, or copy artifacts).  
- Do NOT report natural variations like scanner noise, slight blur, low resolution, faint shadows, or compression artifacts.  
- If no clear tampering is found, respond: **"No visible tampering detected"**.  

### Output Format:
Output a detailed list of findings in the following format:
- **Tampering Status**: "No visible tampering detected" or "Tampering detected"
- **Document Type**: [Type of document, e.g., "Invoice", "Receipt", etc.]
- **Confidence**: [Confidence percentage, e.g., "85%"]
- **Findings**: [List of specific tampering findings, if any]
"""

    try:
        if not os.path.exists(original_image_path):
            logger.error("Image file not found: %s", original_image_path)
            return ["Error: Image file not found"]

        with open(original_image_path, "rb") as img_file:
            image_bytes = img_file.read()

        logger.debug("Sending image to Azure OpenAI for tampering analysis")
        
        client = get_azure_client()
        
        response = client.chat.completions.create(
            model=AZURE_OPENAI_DEPLOYMENT_NAME,
            messages=[
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64.b64encode(image_bytes).decode()}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=500
        )

        text_output = response.choices[0].message.content.strip()
        logger.info("Azure OpenAI analysis completed successfully")
        
        return [line.strip() for line in text_output.split("\n") if line.strip()]

    except ValueError as e:
        logger.error("Configuration error: %s", str(e))
        return [f"Configuration error: {str(e)}"]
    except Exception as e:
        logger.error("Tampering findings analysis failed: %s", str(e), exc_info=True)
        return [f"Error: {str(e)}"]


def tamperCheck(image_path, output_folder, case_number, document_type):
    """
    Main tamper detection logic using YOLO model.
    
    Args:
        image_path: Path to the image to check
        output_folder: Output directory for annotated images
        case_number: Case identifier
        document_type: Type of document being analyzed
        
    Returns:
        dict: Tampering detection results or None if failed
    """
    try:
        if not os.path.exists(image_path):
            logger.warning("Image file not found: %s", image_path)
            return None

        logger.debug("Loading image from: %s", image_path)
        image = cv2.imread(image_path)
        
        if image is None:
            logger.warning("Unable to read image: %s", image_path)
            return None

        logger.debug("Running YOLO model prediction")
        
        # ✅ FIX #4: Validate model before use
        try:
            model = YOLO(MODEL_PATH)
        except Exception as e:
            logger.error("Failed to load YOLO model: %s", str(e))
            return None
            
        results = model.predict(image_path)
        
        if not results or not results[0].boxes:
            logger.info("No tampering detected for: %s", image_path)
            return {
                "tamper_status": "No tampering detected",
                "document_type": "Unknown",
                "confidence": "0%"
            }

        total_score = 0
        detection_count = 0
        names = model.names
        
        logger.debug("Processing %d detections", len(results[0].boxes))
        
        for box in results[0].boxes:
            score = box.conf[0].item()
            total_score += score
            detection_count += 1
            
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            label = names[int(box.cls[0].item())]
            
            # ✅ FIX #10: Use logging instead of print
            logger.debug("Detection: %s with confidence %.2f at (%d,%d,%d,%d)", 
                        label, score, x1, y1, x2, y2)
            
            cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(image, f"{label} {score:.2f}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)

        average_score = total_score / detection_count if detection_count > 0 else 0
        confidence_str = f"{round(average_score * 100)}%"

        # Save annotated output image
        logger.debug("Saving annotated image to: %s", output_folder)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        full_output_folder = os.path.join(script_dir, output_folder)
        os.makedirs(full_output_folder, exist_ok=True)
        
        output_path = os.path.join(full_output_folder, os.path.basename(image_path))
        cv2.imwrite(output_path, image)
        logger.info("Annotated image saved to: %s", output_path)

        tamper_status = "Tampering detected" if average_score >= TAMPER_CONFIDENCE_THRESHOLD else "No tampering detected"
        
        # Get detailed findings
        findings = []
        try:
            findings = getTamperingFindings(image_path)
        except Exception as e:
            logger.error("Error getting tampering findings: %s", str(e))
            findings = ["Error retrieving detailed findings"]
        
        result = {
            "tamper_status": tamper_status,
            "confidence": confidence_str,
            "Findings": findings,
            "case_number": case_number,
            "document_type": document_type
        }
        
        logger.info("Tamper check completed - Status: %s, Confidence: %s", 
                   tamper_status, confidence_str)
        
        return result

    except Exception as e:
        logger.exception("Tamper check failed for %s: %s", image_path, str(e))
        return None