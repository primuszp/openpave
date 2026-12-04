#pragma once

#ifdef __cplusplus
extern "C" {
#endif

typedef struct fem3d_model fem3d_model;

typedef struct fem3d_layer {
	double thickness;   /* mm (0 = semi-infinite) */
	double modulus;     /* MPa */
	double poisson;     /* 0..0.5 */
} fem3d_layer;

typedef struct fem3d_load {
	double x;          /* mm */
	double y;          /* mm */
	double pressure;   /* MPa */
	double radius;     /* mm */
} fem3d_load;

typedef struct fem3d_point {
	double x;
	double y;
	double z;
} fem3d_point;

/* lifecycle */
fem3d_model * fem3d_create();
void fem3d_destroy(fem3d_model * model);

/* inputs */
/* A last layer with thickness 0 is a semi-infinite subgrade; it is meshed
   down to max(25 x depth of its top, 25 x largest load radius). */
int fem3d_set_layers(fem3d_model * model, const fem3d_layer * layers, unsigned n_layers);
int fem3d_set_loads(fem3d_model * model, const fem3d_load * loads, unsigned n_loads);
/* Mesh and solver setters set every value and return 1 on invalid input
   (delta >= 1/256, edge > 0, step >= 2, tol > 0, all finite). 0 no longer
   means "keep the current value". */
int fem3d_set_mesh_params(fem3d_model * model, double delta, double edge, unsigned step);
int fem3d_set_solver_params(fem3d_model * model, double tol);

/* solve */
int fem3d_solve(fem3d_model * model);

/* outputs */
unsigned fem3d_get_node_count(const fem3d_model * model);
int fem3d_get_nodes(const fem3d_model * model, double * xyz, double * disp);

unsigned fem3d_get_element_count(const fem3d_model * model);
int fem3d_eval_elements(const fem3d_model * model,
                        const fem3d_point * local_points,
                        unsigned n_local,
                        double * out_xyz,
                        double * out_data27,
                        unsigned * out_layer_index);

/* error */
int fem3d_get_last_error(const fem3d_model * model, char * buf, unsigned buf_len);

#ifdef __cplusplus
}
#endif
