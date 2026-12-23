"""Full AEI Software text of the e-mails whose stock version carries marketing copy (HU-19).

The page frame copies the one of the credentials e-mail, so every message the platform sends
looks the same: dark blue band, light body, AEI blue button.
"""

# {{ ... }} placeholders belong to the inline-template engine used by the subject.
INVITE_SUBJECT = (
    "{{ object.create_uid.name }} de {{ object.company_id.name }} "
    "te invita a conectarte a AEI Software"
)

# Validity of the invitation link, in days, read from the same parameter the stock text used.
_DAYS = (
    "int(int(object.env['ir.config_parameter'].sudo()"
    ".get_param('auth_signup.signup.validity.hours', 144)) / 24)"
)

INVITE_BODY = f"""
<div style="margin: 0; padding: 0;">
  <table width="600" style="margin: 20px auto; font-family: Arial, sans-serif; border-collapse: collapse;">
    <tr>
      <td style="background-color: #1A2238; padding: 20px; color: #fff; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="margin: 0; font-size: 22px;">Te damos la bienvenida a AEI Software</h1>
      </td>
    </tr>
    <tr>
      <td style="padding: 30px; background-color: #f9f9f9; border: 1px solid #ddd; font-size: 14px; color: #1A2238;">
        <p>Hola <strong><t t-out="object.name or ''"/></strong>,</p>
        <p>
          <t t-out="object.create_uid.name or ''"/> de <t t-out="object.company_id.name or ''"/>
          te invitó a conectarte a AEI Software.
        </p>
        <p style="text-align: center; margin: 28px 0;">
          <a t-att-href="object.partner_id._get_signup_url()"
             style="background-color: #3978f3; color: #fff; padding: 12px 30px; border-radius: 5px; text-decoration: none; font-weight: bold;">
            Aceptar invitación
          </a>
        </p>
        <p><strong>Este enlace es válido durante <t t-out="{_DAYS}"/> días.</strong></p>
        <t t-set="website_url" t-value="object.get_base_url()"/>
        <p>Tu dirección de acceso: <a t-att-href="website_url" t-out="website_url or ''" style="color: #3978f3;"/></p>
        <p>Tu correo para iniciar sesión: <strong><t t-out="object.email or ''"/></strong></p>
        <p>Equipo <t t-out="object.company_id.name or ''"/></p>
      </td>
    </tr>
    <tr>
      <td style="background-color: #555; padding: 15px; color: #aaa; text-align: center; font-size: 12px; border-radius: 0 0 8px 8px;">
        Mensaje automático de la plataforma AEI Software SaaS.
      </td>
    </tr>
  </table>
</div>
"""
