# N.O.V.A. --- MCP Connection Architecture

## Initial scope

The initial release is MCP-ready only. It includes an integration
interface and tool registry design, but no active MCP client or servers.

## Architecture preparation

Define provider-independent interfaces for server registration metadata,
tool discovery, schema validation, permission/scopes, invocation, result
normalisation and audit events.

## Future lifecycle

1.  User/admin explicitly approves connection.
2.  Backend validates server identity and transport.
3.  Permissions/scopes are displayed.
4.  Credentials remain server-side.
5.  Tools are discovered and schemas validated.
6.  Every invocation is authorised and validated.
7.  Results are sanitised and labelled untrusted.
8.  Actions are audited without secrets.

## Security

Explicit permission; least privilege; server-side secrets; input
validation/output sanitisation; network/resource restrictions;
timeouts/rate limits; allowlisting where appropriate; revocation;
prompt-injection protection. No external account actions initially.

## Compatibility

Review each server's provenance, permissions, data handling and
operational risk. MCP is a future integration capability, not an
autonomous agent system. Backend remains responsible for execution.
