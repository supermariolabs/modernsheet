#!/bin/bash
# Send an MSIX to the Microsoft Store as a new submission, if the Store can take it now (SPEC §8.3c).
#
#   tools/msstore_submit.sh PROJECT_DIR MSIX_DIR VERSION      (VERSION as in the MSIX: 0.57.0.0)
#
# Env: TENANT, SELLER, CLIENT, SECRET (Microsoft Entra application), APP (Store ID). Needs the msstore CLI.
# The Store takes one submission at a time and never a version it already has, so:
#   - a submission still in progress (certification, publishing)  → nothing sent, "pending" (exit 0);
#   - the Store already has VERSION or a later one                 → nothing sent, "done" (exit 0);
#   - otherwise `msstore publish` (PROJECT_DIR: a project the CLI recognizes, e.g. the Flutter project of
#     flet build; the package comes from MSIX_DIR); a "Conflict" from the Store counts as "pending".
# The outcome goes to $GITHUB_OUTPUT (result=sent|pending|done|failed) and to the job summary.
set -u
project=$1 msix_dir=$2 version=$3
out=${GITHUB_OUTPUT:-/dev/null} summary=${GITHUB_STEP_SUMMARY:-/dev/null}
plain() { sed 's/\x1b\[[0-9;]*m//g'; }
say() { echo "$1"; echo "$1" >> "$summary"; }

if [ -z "${SECRET:-}" ]; then say "Microsoft Store: no MSSTORE_CLIENT_SECRET, upload the MSIX by hand"; exit 0; fi
msstore reconfigure --tenantId "$TENANT" --sellerId "$SELLER" --clientId "$CLIENT" --clientSecret "$SECRET" > /dev/null

status=$(msstore submission status "$APP" 2>&1 | plain)
if ! grep -q "Could not find a Pending Submission" <<< "$status"; then
    say "Microsoft Store: a submission is still in progress; $version will be sent by the retry workflow."
    grep -i "status" <<< "$status" | tail -1
    echo "result=pending" >> "$out"
    exit 0
fi
# versions of the packages the Store has (the last published submission)
have=$(msstore submission get "$APP" 2>&1 | plain | sed -n 's/.*"Version": *"\([0-9.]*\)".*/\1/p' | sort -V | tail -1)
if [ -n "$have" ] && [ "$(printf '%s\n%s\n' "$have" "$version" | sort -V | tail -1)" = "$have" ]; then
    say "Microsoft Store: already has $have (>= $version), nothing to send."
    echo "result=done" >> "$out"
    exit 0
fi
log=$(msstore publish "$project" --inputDirectory "$msix_dir" --appId "$APP" --verbose 2>&1 | plain)
echo "$log" | tail -40
if grep -q "Submission commit success" <<< "$log"; then
    say "Microsoft Store: $version sent to certification (it goes live by itself when certified)."
    echo "result=sent" >> "$out"
elif grep -q "Conflict" <<< "$log"; then
    say "Microsoft Store: the Store is busy with another submission; $version will be sent by the retry workflow."
    echo "result=pending" >> "$out"
else
    say "Microsoft Store: sending $version failed; see the log, or upload the MSIX by hand."
    echo "result=failed" >> "$out"
    exit 1
fi
