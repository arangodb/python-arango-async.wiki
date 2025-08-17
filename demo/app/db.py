from arangoasync import ArangoClient
from arangoasync.auth import Auth
from arangoasync.typings import UserInfo
import os
from dotenv import load_dotenv

load_dotenv()
ARANGO_URL = os.getenv("ARANGO_URL", "http://localhost:8529")
ARANGO_DB  = os.getenv("ARANGO_DB", "_system")
ARANGO_USER = os.getenv("ARANGO_USER", "root")
ARANGO_PASSWORD = os.getenv("ARANGO_PASSWORD", "")


class Client:
    def __init__(self):
        self._client = None
        self._db = None

    @property
    def db(self):
        return self._db

    async def connect(self):
        if self._client is not None:
            return
        self._client = ArangoClient(hosts=ARANGO_URL)

        # Setup new database
        auth = Auth(
            username="root",
            password="passwd"
        )
        sys_db = await self._client.db("_system", auth=auth)
        if not await sys_db.has_database(ARANGO_DB):
            await sys_db.create_database(ARANGO_DB)

        if await sys_db.has_user(ARANGO_USER) is False:
            await sys_db.create_user(
                UserInfo(
                    user=ARANGO_USER,
                    password=ARANGO_PASSWORD,
                )
            )
        await sys_db.update_permission(ARANGO_USER, "rw", ARANGO_DB)

        auth = Auth(
            username=ARANGO_USER,
            password=ARANGO_PASSWORD
        )
        self._db = await self._client.db(
            ARANGO_DB,
            auth=auth
        )

    async def close(self):
        if self._client is not None:
            await self._client.close()
