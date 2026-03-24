"""This module provides a mixin class that adds a manager property to other classes.

Important Classes:
- HasManagerProperty: A generic abstract base class that includes a manager property.

Important Functions:
- None

Example Usage:
    from your_module import HasManagerProperty

    class MyClass(HasManagerProperty[SomeManagerType]):
        def __init__(self, manager: SomeManagerType):
            super().__init__(manager)

    my_instance = MyClass(manager_instance)
    print(my_instance.manager)
"""
import abc

from beartype.typing import Generic, TypeVar, final

__all__ = [
    'HasManagerProperty'
]


T = TypeVar('T')


class HasManagerProperty(Generic[T], abc.ABC):
    """A generic abstract base class that includes a manager property.

    Attributes:
        _manager (T): The manager instance associated with this class.

    Methods:
        manager: Returns the manager instance.

    Example Usage:
        class MyClass(HasManagerProperty[SomeManagerType]):
            def __init__(self, manager: SomeManagerType):
                super().__init__(manager)

        my_instance = MyClass(manager_instance)
        print(my_instance.manager)

    """

    def __init__(self, manager: T, *args, **kwargs):
        """Initializes the HasManagerProperty with a manager instance.

        Parameters
        ----------
            manager (T): The manager instance to be associated with this class.
            *args: Additional positional arguments.
            **kwargs: Additional keyword arguments.

        Example Usage:
            my_instance = HasManagerProperty(manager_instance)

        """
        # Generic.__init__(self)
        # abc.ABC.__init__(self)
        self._manager: T = manager
        super().__init__(*args, **kwargs)
    
    @final
    @property
    def manager(self):
        """Returns the manager instance associated with this class.

        Returns:
            T: The manager instance.

        Example Usage:
            manager_instance = my_instance.manager

        """
        return self._manager
