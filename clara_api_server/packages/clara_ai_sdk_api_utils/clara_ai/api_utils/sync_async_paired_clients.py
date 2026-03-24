"""This module provides the SyncAsyncPairedClients class, which pairs synchronous and asynchronous client instances.

Important Classes:
- SyncAsyncPairedClients: A generic class that pairs synchronous and asynchronous clients.

Example Usage:
    from sync_async_paired_clients import SyncAsyncPairedClients

    sync_client = SyncClient()
    async_client = AsyncClient()

    paired_clients = SyncAsyncPairedClients(sync_client, async_client)
    print(paired_clients.io)  # Access the synchronous client
    print(paired_clients.aio)  # Access the asynchronous client
"""
from beartype.typing import Generic, TypeVar

# Define a generic type for the client (no bounds on the type)
T = TypeVar('T')
U = TypeVar('U')


class SyncAsyncPairedClients(Generic[T, U]):
    """A class to pair synchronous and asynchronous client instances.

    Attributes:
        _io (T): The synchronous client instance.
        _aio (U): The asynchronous client instance.

    Methods:
        io: Returns the synchronous client.
        aio: Returns the asynchronous client.
        __repr__: Returns a string representation of the paired clients for debugging purposes.

    Example Usage:
        sync_client = SyncClient()
        async_client = AsyncClient()

        paired_clients = SyncAsyncPairedClients(sync_client, async_client)
        print(paired_clients.io)  # Access the synchronous client
        print(paired_clients.aio)  # Access the asynchronous client

    """

    def __init__(self, io: T, aio: U):
        """Initializes the paired sync and async clients.

        Parameters
        ----------
            io (T): Synchronous client instance.
            aio (U): Asynchronous client instance.

        Example Usage:
            sync_client = SyncClient()
            async_client = AsyncClient()

            paired_clients = SyncAsyncPairedClients(sync_client, async_client)

        """
        self._io: T = io
        self._aio: U = aio

    @property
    def io(self) -> T:
        """Returns the synchronous client.

        Returns:
            T: The synchronous client instance.

        Example Usage:
            sync_client = paired_clients.io

        """
        return self._io
    
    @property
    def aio(self) -> U:
        """Returns the asynchronous client.

        Returns:
            U: The asynchronous client instance.

        Example Usage:
            async_client = paired_clients.aio

        """
        return self._aio

    def __repr__(self) -> str:
        """String representation for debugging purposes.

        Returns:
            str: A string representation of the paired clients.

        Example Usage:
            repr(paired_clients)

        """
        return f"SyncAsyncPairedClient(io={repr(self._io)}, aio={repr(self._aio)})"


__all__ = [
    "SyncAsyncPairedClients"
]
