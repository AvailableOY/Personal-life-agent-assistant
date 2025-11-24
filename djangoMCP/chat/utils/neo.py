from py2neo import Graph

graph = Graph("bolt://localhost:7687", auth=("neo4j", "Ouyang_1"), name="neo4j")

# 1. 给定菜名，查询所有食材（及用量）
def get_ingredients_by_recipe(recipe_title: str):
    query = """
    MATCH (r:Recipe {title: $title})-[rel:USES_INGREDIENT]->(i:Ingredient)
    RETURN i.name AS ingredient, rel.amount AS amount
    """
    return list(graph.run(query, title=recipe_title))

# 2. 给定食材名，查询所有使用它的菜谱
def get_recipes_by_ingredient(ingredient_name: str):
    query = """
    MATCH (r:Recipe)-[rel:USES_INGREDIENT]->(i:Ingredient {name: $name})
    RETURN r.title AS recipe, rel.amount AS amount
    """
    return list(graph.run(query, name=ingredient_name))

# 3. 给定菜名，查询所有步骤
def get_steps_by_recipe(recipe_title: str):
    query = """
    MATCH (r:Recipe {title: $title})-[:HAS_STEP]->(s:Step)
    RETURN s.step_index AS index, s.content AS content
    ORDER BY s.step_index
    """
    return list(graph.run(query, title=recipe_title))

# 4. 给定菜名，查询菜谱基本信息
def get_recipe_info(recipe_title: str):
    query = """
    MATCH (r:Recipe {title: $title})
    RETURN r.id AS id, r.intro AS intro, r.level AS level,
           r.duration AS duration, r.flavor AS flavor, r.craft AS craft
    LIMIT 1
    """
    return graph.evaluate(query, title=recipe_title)

# 5. 通用三元组查询（支持部分匹配）
def query_triple(subject=None, predicate=None, obj=None):
    """
    支持以下模式（至少提供两个参数）：
    - subject + predicate → 查 obj
    - predicate + obj → 查 subject
    - subject + obj → 查 predicate（较少用）
    """
    if subject and predicate and not obj:
        # (subject)-[predicate]->(?)
        if predicate == "USES_INGREDIENT":
            return get_ingredients_by_recipe(subject)
        elif predicate == "HAS_STEP":
            return get_steps_by_recipe(subject)
        else:
            raise ValueError(f"不支持的关系类型: {predicate}")
    
    elif predicate and obj and not subject:
        # (?) -[predicate]-> (obj)
        if predicate == "USES_INGREDIENT":
            return get_recipes_by_ingredient(obj)
        else:
            raise ValueError(f"该关系不支持反向查询: {predicate}")
    
    elif subject and obj and not predicate:
        # 检查是否存在关系（可用于验证）
        query = """
        MATCH (a {title: $sub})-[r]-(b {name: $obj})
        RETURN type(r) AS rel_type
        """
        return list(graph.run(query, sub=subject, obj=obj))
    
    else:
        raise ValueError("请至少提供两个参数（subject/predicate/object）")