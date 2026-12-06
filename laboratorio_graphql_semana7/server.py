import strawberry
from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter

from resolvers import Query, Mutation

schema = strawberry.Schema(query=Query, mutation=Mutation)

graphql_app = GraphQLRouter(schema)

app = FastAPI(title="Banco Financiero del Centro - API GraphQL")
app.include_router(graphql_app, prefix="/graphql")


@app.get("/")
def estado():
    return {"mensaje": "API GraphQL de la Sede Central activa. Endpoint: /graphql"}