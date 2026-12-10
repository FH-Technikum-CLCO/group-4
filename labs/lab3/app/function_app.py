"""HTTP API and Azure Table Storage adapter for ShortLink."""

import json
import logging
import os
from functools import lru_cache

import azure.functions as func
from azure.core import MatchConditions
from azure.core.exceptions import (
    AzureError, ResourceExistsError, ResourceModifiedError, ResourceNotFoundError,
)
from azure.data.tables import TableClient, UpdateMode

from shortlink import (
    DuplicateCode, InvalidURL, LinkNotFound, StorageBusy,
    create_link, follow_link, get_link,
)

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


class AzureLinkStore:
    def __init__(self, table):
        self.table = table

    def create(self, code, url):
        try:
            self.table.create_entity({
                "PartitionKey": "links", "RowKey": code, "url": url, "visits": 0,
            })
        except ResourceExistsError as exc:
            raise DuplicateCode() from exc

    def _entity(self, code):
        try:
            return self.table.get_entity(partition_key="links", row_key=code)
        except ResourceNotFoundError as exc:
            raise LinkNotFound() from exc

    def get(self, code):
        entity = self._entity(code)
        return {"code": code, "url": entity["url"], "visits": entity["visits"]}

    def increment(self, code):
        # ETag compare-and-swap prevents losing increments on concurrent requests.
        for _ in range(10):
            entity = self._entity(code)
            visits = entity["visits"] + 1
            try:
                self.table.update_entity(
                    {"PartitionKey": "links", "RowKey": code, "visits": visits},
                    mode=UpdateMode.MERGE,
                    etag=entity.metadata["etag"],
                    match_condition=MatchConditions.IfNotModified,
                )
                return entity["url"]
            except ResourceModifiedError:
                continue
            except ResourceNotFoundError as exc:
                raise LinkNotFound() from exc
        raise StorageBusy()


@lru_cache(maxsize=1)
def store():
    return AzureLinkStore(TableClient.from_connection_string(
        conn_str=os.environ["SHORTLINK_STORAGE"],
        table_name=os.environ["SHORTLINK_TABLE"],
    ))


def response(data, status=200):
    return func.HttpResponse(
        json.dumps(data), status_code=status, mimetype="application/json",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


def unavailable():
    logging.exception("ShortLink storage unavailable")
    return response({"error": "Storage temporarily unavailable. Try again."}, 503)


@app.route(route="links", methods=["POST"])
def create(req: func.HttpRequest) -> func.HttpResponse:
    if len(req.get_body()) > 8192:
        return response({"error": "Request too large."}, 413)
    try:
        body = req.get_json()
        if not isinstance(body, dict):
            raise ValueError()
    except ValueError:
        return response({"error": "Expected a JSON object."}, 400)
    try:
        return response(create_link(store(), body.get("url")), 201)
    except InvalidURL as exc:
        return response({"error": str(exc)}, 400)
    except (AzureError, StorageBusy, KeyError):
        return unavailable()


@app.route(route="links/{code}", methods=["GET"])
def stats(req: func.HttpRequest) -> func.HttpResponse:
    try:
        return response(get_link(store(), req.route_params.get("code")))
    except LinkNotFound:
        return response({"error": "Short link not found."}, 404)
    except (AzureError, StorageBusy, KeyError):
        return unavailable()


@app.route(route="r/{code}", methods=["GET"])
def redirect(req: func.HttpRequest) -> func.HttpResponse:
    try:
        target = follow_link(store(), req.route_params.get("code"))
        return func.HttpResponse(status_code=302, headers={
            "Location": target, "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
        })
    except LinkNotFound:
        return response({"error": "Short link not found."}, 404)
    except (AzureError, StorageBusy, KeyError):
        return unavailable()


@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    return response({"status": "ok"})
