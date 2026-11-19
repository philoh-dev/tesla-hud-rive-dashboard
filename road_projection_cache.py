"""Straight lane geometry and a shared perspective phase for the inner dashes."""

DASH_CYCLES=8
ROWS=DASH_CYCLES+1  # Row zero is the dash entering at the horizon.
DASH_RATIO=.44
DASH_SPAN=DASH_CYCLES-1+DASH_RATIO
PERSPECTIVE_EXPONENT=1.45
CYCLE_LENGTH=10.365  # Retain the calibrated speed-to-scroll cadence.
ROAD_CONTACT_Y=234+50/2.25+51
Y_TOP=.18*480
Y_BOTTOM=.83*480
LANE_WIDTH_TOP=.108*800
LANE_WIDTH_BOTTOM=.207*800
# Convert the 1080p target stroke widths to native artboard units.
INNER_STROKE=(4/2.25,16/2.25)
OUTER_STROKE=(4/2.25,12/2.25)


def fraction(y):
    return (y-Y_TOP)/(Y_BOTTOM-Y_TOP)


def lane_width(y):
    return LANE_WIDTH_TOP+(LANE_WIDTH_BOTTOM-LANE_WIDTH_TOP)*fraction(y)


def boundary_bounds(lane):
    return 400+lane*LANE_WIDTH_TOP,400+lane*LANE_WIDTH_BOTTOM


def boundary_x(lane,y):
    top,bottom=boundary_bounds(lane)
    return top+(bottom-top)*fraction(y)


def stroke_width(y,weights):
    top,bottom=weights
    return top+(bottom-top)*fraction(y)


def sample_name(row,endpoint):
    return f'_laneSample{row}_{endpoint}_Y'


def dash_y(row,end,phase=0):
    position=min(DASH_SPAN,max(0,row-1+end*DASH_RATIO+phase))
    return Y_TOP+(Y_BOTTOM-Y_TOP)*(position/DASH_SPAN)**PERSPECTIVE_EXPONENT


SAMPLE_DEFAULTS={sample_name(row,end):dash_y(row,end)
                 for row in range(ROWS) for end in (0,1)}


def add_projection_cache(scene,road):
    # Foreground dashes scroll out through the baseline while new dashes enter at the horizon.
    for row in range(ROWS):
        for end in (0,1):
            name=sample_name(row,end)
            u=f'min({DASH_SPAN},max(0,{row-1+end*DASH_RATIO}+input))/{DASH_SPAN}'
            y=f'{Y_TOP}+{Y_BOTTOM-Y_TOP}*pow({u},{PERSPECTIVE_EXPONENT})'
            node=scene.node(road,f'Shared road sample {row} {end}',y=SAMPLE_DEFAULTS[name])
            scene.bind(node,'_roadPhase',14,scene.formula(name,y))
            scene.bind(node,name,14).set('direction','true')


def projected_dash_x(lane):
    top,bottom=boundary_bounds(lane)
    return f'{top}+{(bottom-top)/(Y_BOTTOM-Y_TOP)}*(input-{Y_TOP})'


def dash_mid_fraction(row):
    return f'((input+{sample_name(row,0)})/2-{Y_TOP})/{Y_BOTTOM-Y_TOP}'


def dash_stroke_expression(row,weights):
    top,bottom=weights
    return f'{top}+{bottom-top}*({dash_mid_fraction(row)})'


def dash_opacity_expression(row):
    # Hide caps on dashes clipped to zero length at either end of the flow.
    return f'min(1,max(0,2*(input-{sample_name(row,0)})))'
