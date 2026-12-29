# -*- coding: utf-8 -*-
"""Hardened override for helpdesk_mgmt /ticket/close endpoint (HU-16)."""

import logging

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request

from odoo.addons.helpdesk_mgmt.controllers.main import HelpdeskTicketController

_logger = logging.getLogger(__name__)


class SaaSHelpdeskTicketController(HelpdeskTicketController):
    """Enforce CSRF-protected POST and ownership verification when closing portal tickets."""

    @http.route("/ticket/close", type="http", auth="user", methods=["POST"], csrf=True)
    def support_ticket_close(self, **kw):
        """Close a helpdesk ticket only if the caller owns it (or is authorized staff)."""
        ticket_id, stage_id = self._parse_close_params(kw)
        if not ticket_id or not stage_id:
            return request.make_response("Bad Request", status=400)

        ticket = request.env["helpdesk.ticket"].sudo().browse(ticket_id).exists()
        if not ticket:
            return request.make_response("Not Found", status=404)

        if not self._caller_can_close_ticket(ticket, request.env.user):
            _logger.warning(
                "Blocked unauthorized /ticket/close attempt on ticket %s by user %s",
                ticket.id,
                request.env.user.id,
            )
            return request.make_response("Forbidden", status=403)

        stage = request.env["helpdesk.ticket.stage"].sudo().browse(stage_id).exists()
        if not self._stage_allowed_for_ticket(ticket, stage):
            _logger.warning(
                "Blocked invalid close stage %s for ticket %s by user %s",
                stage_id,
                ticket.id,
                request.env.user.id,
            )
            return request.make_response("Forbidden", status=403)

        ticket.stage_id = stage.id
        return request.redirect(f"/my/ticket/{ticket.id}")

    @staticmethod
    def _parse_close_params(params):
        """Extract positive integer ticket_id and stage_id from POST form parameters."""
        try:
            ticket_id = int(params.get("ticket_id"))
            stage_id = int(params.get("stage_id"))
        except (TypeError, ValueError):
            return None, None
        if ticket_id <= 0 or stage_id <= 0:
            return None, None
        return ticket_id, stage_id

    @staticmethod
    def _caller_can_close_ticket(ticket, user):
        """Return True when the user owns the ticket's commercial partner or is authorized staff."""
        if user.has_group("helpdesk_mgmt.group_helpdesk_user_own"):
            try:
                ticket.with_user(user).check_access("read")
                return True
            except AccessError:
                return False
        user_company = user.partner_id.commercial_partner_id
        return bool(user_company) and ticket.partner_id.commercial_partner_id == user_company

    @staticmethod
    def _stage_allowed_for_ticket(ticket, stage):
        """Return True when the target stage can close this ticket from the portal."""
        if not stage or not stage.close_from_portal:
            return False
        if ticket.team_id:
            return stage in ticket.team_id._get_applicable_stages()
        return True
