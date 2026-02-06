"""
Provenance and Lineage Tracking Module
Tracks the complete lineage of data transformations.
"""
import networkx as nx
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProvenanceEngine:
    """
    Tracks and visualizes data provenance.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.provenance_config = config.get('provenance', {})
        self.graph = nx.DiGraph()
        self.provenance_data = {
            'created': datetime.now().isoformat(),
            'nodes': [],
            'edges': [],
            'transformations': []
        }
    
    def add_source_node(self, source_name: str, metadata: Dict[str, Any]) -> None:
        """
        Add a source data node to the provenance graph.
        """
        node_id = f"source:{source_name}"
        
        self.graph.add_node(
            node_id,
            type='source',
            name=source_name,
            metadata=metadata,
            timestamp=datetime.now().isoformat()
        )
        
        self.provenance_data['nodes'].append({
            'id': node_id,
            'type': 'source',
            'name': source_name,
            'metadata': metadata
        })
        
        logger.debug(f"Added source node: {source_name}")
    
    def add_transformation_node(
        self,
        transformation_id: str,
        transformation_type: str,
        description: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Add a transformation node to the provenance graph.
        """
        node_id = f"transform:{transformation_id}"
        
        self.graph.add_node(
            node_id,
            type='transformation',
            transformation_type=transformation_type,
            description=description,
            parameters=parameters or {},
            timestamp=datetime.now().isoformat()
        )
        
        self.provenance_data['nodes'].append({
            'id': node_id,
            'type': 'transformation',
            'transformation_type': transformation_type,
            'description': description,
            'parameters': parameters
        })
        
        self.provenance_data['transformations'].append({
            'id': transformation_id,
            'type': transformation_type,
            'description': description,
            'timestamp': datetime.now().isoformat()
        })
    
    def add_output_node(self, output_name: str, metadata: Dict[str, Any]) -> None:
        """
        Add an output data node to the provenance graph.
        """
        node_id = f"output:{output_name}"
        
        self.graph.add_node(
            node_id,
            type='output',
            name=output_name,
            metadata=metadata,
            timestamp=datetime.now().isoformat()
        )
        
        self.provenance_data['nodes'].append({
            'id': node_id,
            'type': 'output',
            'name': output_name,
            'metadata': metadata
        })
    
    def add_edge(
        self,
        from_node: str,
        to_node: str,
        relationship: str = 'derives_from'
    ) -> None:
        """
        Add an edge representing a data flow or derivation.
        """
        self.graph.add_edge(from_node, to_node, relationship=relationship)
        
        self.provenance_data['edges'].append({
            'from': from_node,
            'to': to_node,
            'relationship': relationship
        })
    
    def track_ingestion(self, ingestion_metadata: Dict[str, Any]) -> None:
        """
        Track data ingestion phase.
        """
        for dataset_name, metadata in ingestion_metadata.items():
            self.add_source_node(dataset_name, metadata)
            
            # Add ingestion transformation
            transform_id = f"ingest_{dataset_name}"
            self.add_transformation_node(
                transform_id,
                'ingestion',
                f"Loaded and standardized {dataset_name}",
                {'source_file': metadata.get('source_file')}
            )
            
            self.add_edge(f"source:{dataset_name}", f"transform:{transform_id}")
    
    def track_profiling(self, dataset_names: List[str]) -> None:
        """
        Track profiling phase.
        """
        transform_id = "profiling_all"
        self.add_transformation_node(
            transform_id,
            'profiling',
            "Generated metadata catalog for all datasets"
        )
        
        for dataset_name in dataset_names:
            self.add_edge(f"source:{dataset_name}", f"transform:{transform_id}")
    
    def track_llm_description(self, dataset_names: List[str]) -> None:
        """
        Track LLM description generation phase.
        """
        transform_id = "llm_description"
        self.add_transformation_node(
            transform_id,
            'llm_description',
            "Generated natural language descriptions using LLM"
        )
        
        for dataset_name in dataset_names:
            self.add_edge(f"source:{dataset_name}", f"transform:{transform_id}")
    
    def track_semantic_typing(self, dataset_names: List[str]) -> None:
        """
        Track semantic typing phase.
        """
        transform_id = "semantic_typing"
        self.add_transformation_node(
            transform_id,
            'semantic_typing',
            "Classified columns into semantic types"
        )
        
        for dataset_name in dataset_names:
            self.add_edge(f"source:{dataset_name}", f"transform:{transform_id}")
    
    def track_schema_matching(self, join_suggestions: List[Dict[str, Any]]) -> None:
        """
        Track schema matching phase.
        """
        transform_id = "schema_matching"
        self.add_transformation_node(
            transform_id,
            'schema_matching',
            f"Identified {len(join_suggestions)} potential joins",
            {'num_suggestions': len(join_suggestions)}
        )
    
    def track_entity_resolution(self, dataset_names: List[str]) -> None:
        """
        Track entity resolution phase.
        """
        for dataset_name in dataset_names:
            transform_id = f"entity_resolution_{dataset_name}"
            self.add_transformation_node(
                transform_id,
                'entity_resolution',
                f"Resolved duplicate entities in {dataset_name}"
            )
            
            self.add_edge(f"source:{dataset_name}", f"transform:{transform_id}")
    
    def track_cleaning(self, cleaning_reports: Dict[str, Any]) -> None:
        """
        Track data cleaning phase.
        """
        for dataset_name, report in cleaning_reports.items():
            transform_id = f"cleaning_{dataset_name}"
            
            actions = [col['actions'] for col in report.get('columns_cleaned', [])]
            
            self.add_transformation_node(
                transform_id,
                'cleaning',
                f"Applied purpose-driven cleaning to {dataset_name}",
                {'columns_cleaned': len(report.get('columns_cleaned', []))}
            )
            
            # Link from entity resolution or source
            source_transform = f"transform:entity_resolution_{dataset_name}"
            if source_transform in self.graph:
                self.add_edge(source_transform, f"transform:{transform_id}")
            else:
                self.add_edge(f"source:{dataset_name}", f"transform:{transform_id}")
            
            # Add cleaned output node
            output_name = f"{dataset_name}_cleaned"
            self.add_output_node(output_name, {
                'original_dataset': dataset_name,
                'cleaning_summary': report.get('summary', {})
            })
            
            self.add_edge(f"transform:{transform_id}", f"output:{output_name}")
    
    def track_warehouse_construction(self, dataset_names: List[str]) -> None:
        """
        Track warehouse construction phase.
        """
        transform_id = "warehouse_construction"
        self.add_transformation_node(
            transform_id,
            'warehouse',
            f"Loaded {len(dataset_names)} tables into SQL warehouse"
        )
        
        for dataset_name in dataset_names:
            cleaned_name = f"{dataset_name}_cleaned"
            if f"output:{cleaned_name}" in self.graph:
                self.add_edge(f"output:{cleaned_name}", f"transform:{transform_id}")
        
        # Add final warehouse output
        self.add_output_node("data_warehouse", {
            'tables': dataset_names,
            'warehouse_type': 'DuckDB'
        })
        
        self.add_edge(f"transform:{transform_id}", "output:data_warehouse")
    
    def get_lineage(self, node_id: str) -> Dict[str, Any]:
        """
        Get the complete lineage for a specific node.
        """
        if node_id not in self.graph:
            return {}
        
        # Get all ancestors (backward lineage)
        ancestors = nx.ancestors(self.graph, node_id)
        
        # Get all descendants (forward lineage)
        descendants = nx.descendants(self.graph, node_id)
        
        return {
            'node': node_id,
            'ancestors': list(ancestors),
            'descendants': list(descendants),
            'ancestor_count': len(ancestors),
            'descendant_count': len(descendants)
        }
    
    def export_provenance(self, output_path: str) -> None:
        """
        Export provenance data to JSON file.
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(self.provenance_data, f, indent=2)
        
        logger.info(f"Provenance data exported to: {output_path}")
    
    def export_graph(self, output_path: str, format: str = 'json') -> None:
        """
        Export provenance graph in various formats.
        Default is JSON as it handles complex data types.
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        try:
            if format == 'json':
                from networkx.readwrite import json_graph
                data = json_graph.node_link_data(self.graph)
                with open(output_path, 'w') as f:
                    json.dump(data, f, indent=2)
            
            elif format == 'graphml':
                # GraphML doesn't support dict values, so convert them to JSON strings
                graph_copy = self.graph.copy()
                for node in graph_copy.nodes():
                    for key, value in list(graph_copy.nodes[node].items()):
                        if isinstance(value, dict):
                            graph_copy.nodes[node][key] = json.dumps(value)
                nx.write_graphml(graph_copy, output_path)
            
            elif format == 'gexf':
                nx.write_gexf(self.graph, output_path)
            
            logger.info(f"Provenance graph exported to: {output_path} ({format})")
        
        except Exception as e:
            logger.warning(f"Failed to export graph in {format} format: {e}")
            # Try JSON as fallback
            if format != 'json':
                logger.info("Attempting JSON export as fallback...")
                json_path = output_path.rsplit('.', 1)[0] + '.json'
                try:
                    from networkx.readwrite import json_graph
                    data = json_graph.node_link_data(self.graph)
                    with open(json_path, 'w') as f:
                        json.dump(data, f, indent=2)
                    logger.info(f"Provenance graph exported to: {json_path} (json - fallback)")
                except Exception as e2:
                    logger.error(f"Fallback JSON export also failed: {e2}")
    
    def visualize(self, output_path: str) -> None:
        """
        Create a visual representation of the provenance graph.
        """
        try:
            import matplotlib.pyplot as plt
            
            plt.figure(figsize=(16, 12))
            
            # Create layout
            pos = nx.spring_layout(self.graph, k=2, iterations=50)
            
            # Color nodes by type
            node_colors = []
            for node in self.graph.nodes():
                node_type = self.graph.nodes[node].get('type', 'unknown')
                if node_type == 'source':
                    node_colors.append('lightblue')
                elif node_type == 'transformation':
                    node_colors.append('lightgreen')
                elif node_type == 'output':
                    node_colors.append('lightcoral')
                else:
                    node_colors.append('lightgray')
            
            # Draw
            nx.draw(
                self.graph,
                pos,
                node_color=node_colors,
                with_labels=True,
                node_size=3000,
                font_size=8,
                font_weight='bold',
                arrows=True,
                edge_color='gray',
                arrowsize=20
            )
            
            plt.title("Data Provenance Graph", fontsize=16, fontweight='bold')
            plt.tight_layout()
            
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Provenance visualization saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error creating visualization: {e}")
    
    def get_provenance_data(self) -> Dict[str, Any]:
        """
        Get complete provenance data.
        """
        return self.provenance_data

