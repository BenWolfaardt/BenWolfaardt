from __future__ import annotations

import pytest

from profile_gen.adapters.config.loader import load_content
from profile_gen.core.models.chain_view import ChainView
from profile_gen.core.models.profile_content import ProfileContent
from tests.factories import CONFIG, make_view


@pytest.fixture
def view() -> ChainView:
    return make_view()


@pytest.fixture
def content() -> ProfileContent:
    return load_content(CONFIG)
