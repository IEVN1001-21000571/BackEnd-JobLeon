import requests

RAW_KEY = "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" 

BREVO_API_KEY = RAW_KEY.strip()

def send_verification_email(user_email, user_name, code):
    API_KEY = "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" 

    FINAL_KEY = API_KEY.strip()

    url = "https://api.brevo.com/v3/smtp/email"
    
    SENDER_EMAIL = "urielquinterobcsalv@gmail.com" 

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            /* Estilos básicos para clientes de correo que los soporten */
            body {{ margin: 0; padding: 0; background-color: #f4f6f8; font-family: 'Helvetica', 'Arial', sans-serif; }}
        </style>
    </head>
    <body style="margin: 0; padding: 0; background-color: #f4f6f8;">
        
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; overflow: hidden; margin-top: 40px; margin-bottom: 40px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            
            <div style="background-color: #1B3A5B; padding: 20px; text-align: center;">
                <h1 style="margin: 0; color: #ffffff; font-size: 24px; font-weight: bold; letter-spacing: 1px;">
                    Job<span style="color: #FF6B00;">Leon</span>
                </h1>
            </div>

            <div style="padding: 40px 30px; text-align: center; color: #333333;">
                
                <h2 style="color: #1B3A5B; font-family: 'Georgia', serif; font-size: 24px; margin-bottom: 20px;">
                    Verifica tu cuenta
                </h2>
                
                <p style="font-size: 16px; line-height: 1.5; color: #555555; margin-bottom: 30px;">
                    Hola <strong>{user_name}</strong>,<br>
                    Estás a un solo paso de encontrar al experto ideal. Usa el siguiente código para validar tu identidad:
                </p>

                <div style="background-color: #f8f9fa; border: 2px dashed #1B3A5B; border-radius: 8px; padding: 20px; margin: 0 auto; display: inline-block;">
                    <span style="font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #FF6B00; display: block;">
                        {code}
                    </span>
                </div>

                <p style="font-size: 14px; color: #999999; margin-top: 30px;">
                    Este código expirará pronto. Si no creaste una cuenta en JobLeon, puedes ignorar este correo.
                </p>
            </div>

            <div style="background-color: #e9ecef; padding: 15px; text-align: center; font-size: 12px; color: #666666;">
                <p style="margin: 0;">&copy; 2025 JobLeon. Todos los derechos reservados.</p>
                <p style="margin: 5px 0 0 0;">León, Guanajuato, México.</p>
            </div>
        </div>

    </body>
    </html>
    """

    payload = {
        "sender": {"name": "JobLeon App", "email": SENDER_EMAIL},
        "to": [{"email": user_email, "name": user_name}],
        "subject": f"Código: {code}",
        "htmlContent": html_content
    }
    
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "api-key": FINAL_KEY
    }
    
    print(f"--- [DEBUG] Intentando enviar correo a {user_email} ---")
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        
        print(f"--- [DEBUG] Status Code: {response.status_code}")
        print(f"--- [DEBUG] Respuesta Brevo: {response.text}")

        if response.status_code == 201:
            return True
        else:
            return False
            
    except Exception as e:
        print(f"--- [DEBUG] Error Crítico Python: {e}")
        return False